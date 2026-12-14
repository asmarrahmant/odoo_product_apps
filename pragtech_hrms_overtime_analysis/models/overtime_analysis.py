from odoo import models, fields, api, _
from dateutil.relativedelta import relativedelta
from odoo.exceptions import UserError
import logging
import re
from odoo.http import request
from openai import OpenAI

_logger = logging.getLogger(__name__)

class OvertimeAnalysis(models.Model):
    _name = 'overtime.analysis'
    _description = 'Overtime Analysis'

    sequence = fields.Char(string='Sequence', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string="Employee", required=True)
    total_overtime_hours = fields.Char(string="Total Overtime Hours")
    productivity_score = fields.Float(string="Productivity Score")
    analysis_result = fields.Text(string="Analysis Summary")
    # user_id = fields.Many2one('res.users',string="User", required=True, help="Select the employee's user")

    @api.model
    def create(self, vals_list):
        if isinstance(vals_list, dict):
            vals_list = [vals_list]  # Wrap single dict into list

        for vals in vals_list:
            if vals.get('sequence', _('New')) == _('New'):
                vals['sequence'] = self.env['ir.sequence'].next_by_code('overtime.analysis') or _('New')
        return super(OvertimeAnalysis, self).create(vals_list)

    def calculate_overtime(self):
        if not self.employee_id:
            raise UserError(_("Please select an employee for overtime analysis."))

        employee = self.employee_id
        total_overtime = 0
        attendance_records = self.env['hr.attendance'].search([('employee_id', '=', employee.id)])

        if not attendance_records:
            raise UserError(_(f"'{employee.name}' Don't have any attendance records."))

        extra_hours = 0

        for record in attendance_records:
            validated_overtime_hours = record.validated_overtime_hours
            extra_hours += validated_overtime_hours

        sign = "-" if extra_hours < 0 else ""  # Preserve negative sign
        extra_hours = abs(extra_hours)  # Work with absolute value
        hours = int(extra_hours)
        minutes = round((extra_hours - hours) * 60)

        total_overtime = f"{sign}{hours:02d}:{minutes:02d}"
        _logger.info(f"Total Overtime: {total_overtime}")
        
        productivity_data = self.get_productivity_data(employee)
        _logger.info(f"Productivity score for {employee.name}: {productivity_data}")

        analysis_summary = self.analyze_with_openai(employee.name, total_overtime, productivity_data)
        _logger.info(f"AI Response: {analysis_summary}")
        
        self.total_overtime_hours = total_overtime
        self.productivity_score = productivity_data
        self.analysis_result = analysis_summary

    def get_productivity_data(self, employee):
        """
        Fetches and calculates the exact productivity score for the given employee 
        based on their latest appraisal assessment note and completed tasks.
        """
        feedback_score = 0
        task_completion_score = 0
        total_score = 0

        # Fetch the latest appraisal's assessment note from hr.appraisal
        appraisals = self.env['hr.appraisal'].search([('employee_id', '=', employee.id)], order='date_close desc', limit=1)
        print(f"Appraisal: {appraisals}")
        if not appraisals:
            raise UserError(_("No appraisal found for this employee. Please add an appraisal first."))
        
        if not appraisals.assessment_note:
            raise UserError(_(f"Please add 'Final Rating' for '{employee.name}' in Appraisal module at confirmed status."))

        print(f"Feedback Score: {feedback_score}")

        total_tasks = self.env['project.task'].search_count([
            ('user_ids', '=', employee.user_id.id),  # Check if employee is in the assignees
        ])

        if not total_tasks:
            raise UserError(_(f"'{employee.name}' Don't have any tasks in the last 6 months."))

        _logger.info(f"Total Tasks: {total_tasks}")

        # Calculate task completion performance (completed tasks in the last 6 months)
        completed_tasks = self.env['project.task'].search_count([
            ('user_ids', '=', employee.user_id.id),
            ('stage_id.name', '=', 'Done'),
            ('write_date', '>=', fields.Date.today() - relativedelta(months=6))
        ])

        if not completed_tasks:
            raise UserError(_(f"'{employee.name}' Don't have any completed tasks in the last 6 months."))

        _logger.info(f"Completed Tasks: {completed_tasks}")

        if total_tasks > 0:
            task_completion_score = (completed_tasks / total_tasks) * 100

        # Combine feedback score and task completion score (adjust weighting as needed)
        if feedback_score and task_completion_score:
            total_score = (feedback_score * 0.5) + (task_completion_score * 0.5)
        elif feedback_score:
            total_score = feedback_score
        elif task_completion_score:
            total_score = task_completion_score

        return total_score
    
    def clean_ai_response(self,response_text):
        """
        Remove unwanted characters such as #, *, and - from the AI response.
        """
        cleaned_text = re.sub(r'[#*]', '', response_text)  # Remove # and *
        return cleaned_text

    def evaluate_feedback(self, assessment_note):
        """
        Evaluates the assessment note and returns a score based on keyword analysis.
        """
        if not assessment_note:
            return 50  # Default score if no assessment note is provided

        note_text = assessment_note.name if assessment_note.name else ''

        note_text = note_text.lower()
        if "good" in note_text:
            return 90
        elif "strongly exceed expectations" in note_text:
            return 75
        elif "exceeds expectations" in note_text:
            return 60
        elif "meets expectations" in note_text:
            return 40
        elif "needs improvement" in note_text:
            return 30
        else:
            return 50  # Default score for unspecified feedback


    def analyze_with_openai(self, employee_name, total_overtime, productivity_score):

        prompt = (
            f"Analyze the following data for {employee_name}: "
            f"Total Overtime Hours: {total_overtime}, Productivity Score: {productivity_score}. "
            "Provide insights on how overtime might be affecting productivity and suggest improvements."
        )

        # Check if the API key is available
        api_key = request.env['ir.config_parameter'].sudo().get_param('pragtech_hrms.openai_api')

        if not api_key:
            raise UserError(_("API key for OpenAI is not configured. Please set it in the settings configuration."))
            
        try:
            client = OpenAI(api_key=api_key)

            completion = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are an expert HR skill analyst."},
                    {"role": "user", "content": prompt}
                ]
            )
            response = completion.choices[0].message.content

            # Clean the response text
            cleaned_response = self.clean_ai_response(response)

            return cleaned_response

        except Exception as e:
            _logger.error(f"Error in AI processing: {e}")


        # Show a notification message to the user
        return {
            'effect': {
                'fadeout': 'slow',
                'message': 'AI overtime analysis completed successfully!',
                'type': 'rainbow_man'
            }
        }