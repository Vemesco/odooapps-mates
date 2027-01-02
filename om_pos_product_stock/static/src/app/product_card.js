import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { ProductCard } from "@point_of_sale/app/generic_components/product_card/product_card";
import { ProductInfoPopup } from "@point_of_sale/app/screens/product_screen/product_info_popup/product_info_popup";

patch(ProductCard.prototype, {
    setup() {
        super.setup(...arguments);
        this.omPos = usePos();
    },

    get omOnHand() {
        // `omStock` is the figure the Odoo Mates POS interface already shows on the card.
        if (!this.omPos.config.om_show_stock || this.omStock) {
            return null;
        }
        const quantity = this.omPos.omGetProductStock(this.props.product);
        return quantity === null
            ? null
            : { text: this.omPos.omFormatQuantity(quantity), isEmpty: quantity <= 0 };
    },
});

patch(ProductInfoPopup.prototype, {
    get omOnHand() {
        const quantity = this.pos.omGetProductStock(this.props.product);
        return quantity === null
            ? null
            : {
                  text: this.pos.omFormatQuantity(quantity),
                  label: this.omStockLabel,
                  isEmpty: quantity <= 0,
                  unit: this.props.product.uom_id?.name,
              };
    },

    get omStockLabel() {
        const isForecast = this.pos.config.om_show_stock_type === "forecast";
        if (this.pos.config.om_show_stock_of === "company") {
            return isForecast ? _t("forecast in all warehouses") : _t("on hand in all warehouses");
        }
        const location = this.pos.omStock.location;
        return isForecast ? _t("forecast in %s", location) : _t("on hand in %s", location);
    },
});
