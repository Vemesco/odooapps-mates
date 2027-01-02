from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_om_negative_policy = fields.Selection(related='pos_config_id.om_negative_policy',
                                              string='Negative Stock in this POS', readonly=False)
