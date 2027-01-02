from collections import defaultdict

from odoo import fields, models
from odoo.tools import float_round


class PosConfig(models.Model):
    _inherit = 'pos.config'

    om_show_stock = fields.Boolean('Show Stock on Products', default=True)
    om_show_stock_type = fields.Selection([
        ('on_hand', 'On Hand'),
        ('forecast', 'Forecast'),
    ], 'Quantity Shown', default='on_hand', required=True,
        help="On Hand: what is in the stock now.\n"
             "Forecast: on hand, plus the planned receipts, less the planned deliveries.")
    om_show_stock_of = fields.Selection([
        ('location', 'This Point of Sale'),
        ('company', 'All Warehouses'),
    ], 'Stock Of', default='location', required=True,
        help="This Point of Sale: the location its products leave from.\n"
             "All Warehouses: all the warehouses of the company.")

    def om_stock_get(self, product_ids):
        """ The stock of the products, for the Point of Sale screen. """
        self.ensure_one()
        self.check_access('read')
        products = self.env['product.product'].sudo().with_context(active_test=False).search([
            ('id', 'in', product_ids)])
        config = self.sudo()
        stock, kits = config._om_stock_get(products)
        shown = config._om_stock_get_shown(self.env['product.product'].sudo().union(*stock), stock)
        return {
            'products': {
                product.id: {**config._om_stock_prepare(product, data), 'shown': shown[product]}
                for product, data in stock.items()
            },
            'kits': {
                kit.id: [[component.id, quantity] for component, quantity in components.items() if component in stock]
                for kit, components in kits.items()
            },
            'location': config.picking_type_id.default_location_src_id.display_name,
        }

    def _om_stock_prepare(self, product, data):
        return {
            'name': product.display_name,
            'unit': product.uom_id.name,
            'quantity': data['quantity'],
        }

    def _om_stock_get(self, products):
        """ The stock left in the location this POS sells from, for the storable products and the components of the
        kits. The orders already paid whose stock moves at the closing of their session are taken off.

        :return: tuple ({product: {quantity}}, {kit: {component: quantity}})
        """
        self.ensure_one()
        kits = products._om_stock_get_components(self.company_id)
        products = products.filtered(lambda product: product not in kits)
        products |= self.env['product.product'].union(*(
            component for components in kits.values() for component in components))
        products = products.filtered('is_storable')
        quantities = self._om_stock_get_quantities(products, self.picking_type_id.default_location_src_id)
        return {product: {'quantity': quantities[product]} for product in products}, kits

    def _om_stock_get_shown(self, products, stock):
        """ The figure of the product cards: what the settings of the Point of Sale ask for. """
        self.ensure_one()
        if self.om_show_stock_type == 'on_hand' and self.om_show_stock_of == 'location':
            return {product: data['quantity'] for product, data in stock.items()}
        locations = self.picking_type_id.default_location_src_id
        if self.om_show_stock_of == 'company':
            locations = self.env['stock.warehouse'].search([
                ('company_id', '=', self.company_id.id)]).view_location_id
        return self._om_stock_get_quantities(products, locations, forecast=self.om_show_stock_type == 'forecast')

    def _om_stock_get_quantities(self, products, locations, forecast=False):
        if forecast:
            quantities = {
                product: product.virtual_available
                for product in products.with_company(self.company_id).with_context(location=locations.ids)
            }
        else:
            quantities = dict(self.env['stock.quant']._read_group(
                [('product_id', 'in', products.ids), ('location_id', 'child_of', locations.ids)],
                ['product_id'], ['quantity:sum'],
            ))
        waiting = self._om_stock_get_waiting(locations)
        return {
            product: float_round(
                quantities.get(product, 0.0) - waiting.get(product, 0.0), precision_rounding=product.uom_id.rounding)
            for product in products
        }

    def _om_stock_get_waiting(self, locations):
        """ What the paid orders of the open sessions still have to take from the locations. """
        waiting = defaultdict(float)
        domain = [
            ('order_id.session_id.state', '!=', 'closed'),
            ('order_id.session_id.update_stock_at_closing', '=', True),
            ('order_id.session_id.config_id.picking_type_id.default_location_src_id', 'child_of', locations.ids),
            ('order_id.state', 'in', ('paid', 'done', 'invoiced')),
            ('order_id.shipping_date', '=', False),
            ('order_id.picking_ids', '=', False),
            ('product_id.type', '=', 'consu'),
        ]
        for product, quantity in self.env['pos.order.line']._read_group(domain, ['product_id'], ['qty:sum']):
            waiting[product] += quantity
        kits = self.env['product.product'].union(*waiting)._om_stock_get_components(self.company_id)
        for kit, components in kits.items():
            quantity = waiting.pop(kit)
            for component, component_quantity in components.items():
                waiting[component] += quantity * component_quantity
        return waiting
