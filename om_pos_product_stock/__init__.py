from . import models


def _post_init_hook(env):
    """ Keep the choice made when this setting was part of the negative stock app. """
    env.cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_schema = current_schema AND table_name = 'pos_config' AND column_name = 'om_negative_show_stock'
    """)
    if env.cr.rowcount:
        env.cr.execute("UPDATE pos_config SET om_show_stock = COALESCE(om_negative_show_stock, FALSE)")
        env['pos.config'].invalidate_model(['om_show_stock'])
