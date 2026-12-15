from odoo import models, fields, api

class EmployeeInherit(models.Model):
    _inherit = 'hr.employee'

    # user_id = fields.Many2one('res.users',string="User", required=True, help="Select the employee's user")