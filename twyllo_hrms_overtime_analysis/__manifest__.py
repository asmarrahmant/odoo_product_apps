# -*- coding: utf-8 -*-
{
    'name': "HRMS AI Overtime Analysis",
    'version': '1.0',
    'category': 'Services',
    'author': "Pragmatic TechSoft Pvt Ltd.",
    'website': 'http://www.pragtech.co.in',
    'summary': "Measure and analyse overtime work and its impact on productivity.",
    'description': """
In this Overtime Analysis, the AI will measure and analyse overtime work and its impact on 
productivity, using the total tasks, completed tasks, productivity score, 
extra worked time, and appraisal rating of the particular employee.
    """,
    'depends': ['base','hr', 'hr_attendance', 'hr_appraisal','hr_attendance_gantt', 'project'],
    'data': [
        'security/ir.model.access.csv',
        'views/overtime_analysis_view.xml',
        'views/res_config_settings_view.xml',
        'views/hr_employee.xml',
        'views/menu.xml',
    ],
    'external_dependencies': {
        'python': ['openai'],  # Install the 'openai' package
    },
    'images': ['static/description/hrms_ai_overtime_analysis_app.gif'],
    'live_test_url': 'http://www.pragtech.co.in/company/proposal-form.html?id=103&name=HRMS-AI-Overtime-Analysis',
    'currency': 'USD',
    'license': 'OPL-1',
    'price': 99.00,
    'installable': True,
    'application': True,
    'auto_install': False,
}