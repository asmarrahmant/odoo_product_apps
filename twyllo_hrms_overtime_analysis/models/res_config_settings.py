from odoo import models, fields

class GeneralSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    openai_api = fields.Char(string='OpenAI API KEY', config_parameter='pragtech_hrms.openai_api')



