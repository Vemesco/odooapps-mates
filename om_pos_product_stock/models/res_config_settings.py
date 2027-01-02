from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_om_show_stock = fields.Boolean(related='pos_config_id.om_show_stock', readonly=False)
    pos_om_show_stock_type = fields.Selection(related='pos_config_id.om_show_stock_type', readonly=False)
    pos_om_show_stock_of = fields.Selection(related='pos_config_id.om_show_stock_of', readonly=False)
