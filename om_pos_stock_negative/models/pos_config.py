from odoo import fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    om_negative_policy = fields.Selection([
        ('product', 'Follow the Product'),
        ('allow', 'Allow'),
        ('warn', 'Warn'),
        ('block', 'Block'),
    ], 'Negative Stock', default='product', required=True,
        help="When an order takes more than the stock of the location this Point of Sale sells from.\n"
             "Follow the Product: the policy of the product, its category, the location, the warehouse or the company.")

    def om_stock_get(self, product_ids):
        return {
            **super().om_stock_get(product_ids),
            'can_override': self.env['om.stock.negative']._can_override()
            or self.env.user.has_group('point_of_sale.group_pos_manager'),
        }

    def _om_stock_prepare(self, product, data):
        return {
            **super()._om_stock_prepare(product, data),
            'tolerance': max(product.om_negative_tolerance, 0.0),
            'policy': 'allow' if data['exception'] else data['policy'],
        }

    def _om_stock_get(self, products):
        """ Each product comes with its policy, where the policy is set, and the exception that lifts it. """
        stock, kits = super()._om_stock_get(products)
        location, company = self.picking_type_id.default_location_src_id, self.company_id
        exceptions = self.env['om.stock.negative']._get_exceptions(company)
        for product, data in stock.items():
            data['policy'], data['source'] = self._om_negative_get_policy(product, location, company)
            data['exception'] = exceptions.filtered(
                lambda exception, product=product: exception._matches(product, location))[:1]
        return stock, kits

    def _om_negative_get_policy(self, product, location, company):
        if self.om_negative_policy and self.om_negative_policy != 'product':
            return self.om_negative_policy, self
        return self.env['om.stock.negative']._get_policy(product, location, company)
