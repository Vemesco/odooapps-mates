{
    'name': 'POS Product Stock - Show Stock Quantity in Point of Sale',
    'version': '18.0.1.0.0',
    'category': 'Sales/Point of Sale',
    'summary': 'Display the stock quantity on the product cards of the Point of Sale: on hand or forecast, of the '
               'POS location or of all warehouses, out of stock products in red, with variants and kits',
    'author': 'Odoo Mates',
    'maintainer': 'Odoo Mates',
    'support': 'odoomates@gmail.com',
    'license': 'LGPL-3',
    'depends': ['point_of_sale'],
    'data': [
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'om_pos_product_stock/static/src/**/*',
        ],
    },
    'post_init_hook': '_post_init_hook',
    'images': ['static/description/banner.gif'],
}
