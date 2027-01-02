import { patch } from "@web/core/utils/patch";
import { formatFloat } from "@web/core/utils/numbers";
import { PosStore } from "@point_of_sale/app/store/pos_store";

const REFRESH_TIMEOUT = 4000;

patch(PosStore.prototype, {
    async setup() {
        // Stock of the products, by id: never saved, always from the server.
        this.omStock = { products: {}, kits: {}, location: "", upToDate: false };
        await super.setup(...arguments);
        this.models["product.product"].addEventListener("create", ({ ids }) => {
            const unknown = this.omGetStockableProductIds(ids).filter(
                (id) => !(id in this.omStock.products) && !(id in this.omStock.kits)
            );
            if (unknown.length) {
                this.omRefreshStock(unknown);
            }
        });
        window.addEventListener("online", () => this.omRefreshStock());
    },

    async afterProcessServerData() {
        const result = await super.afterProcessServerData(...arguments);
        this.omRefreshStock();
        return result;
    },

    async postSyncAllOrders(orders) {
        const result = await super.postSyncAllOrders(...arguments);
        const products = new Set();
        for (const order of orders) {
            if (order.finalized) {
                order.lines.forEach((line) => line.product_id && products.add(line.product_id.id));
            }
        }
        if (products.size) {
            this.omRefreshStock([...products]);
        }
        return result;
    },

    // ------------------------------------------------------------------
    // Stock
    // ------------------------------------------------------------------

    omGetStockableProductIds(ids = null) {
        const products = ids
            ? ids.map((id) => this.models["product.product"].get(id)).filter(Boolean)
            : this.models["product.product"].getAll();
        return products.filter((product) => product.type === "consu").map((product) => product.id);
    },

    /** Whether this Point of Sale reads the stock at all. */
    get omNeedsStock() {
        return this.config.om_show_stock;
    },

    /**
     * @returns {Promise<boolean>} whether the server answered
     */
    async omRefreshStock(productIds = this.omGetStockableProductIds()) {
        if (!this.omNeedsStock) {
            return true;
        }
        let timeout;
        try {
            if (this.data.network.offline) {
                throw new Error("offline");
            }
            const answer = this.data.call("pos.config", "om_stock_get", [
                [this.config.id],
                productIds,
            ]);
            const result = await Promise.race([
                answer,
                new Promise((resolve, reject) => {
                    timeout = setTimeout(() => reject(new Error("timeout")), REFRESH_TIMEOUT);
                }),
            ]);
            const products = { ...this.omStock.products };
            const kits = { ...this.omStock.kits };
            for (const id of productIds) {
                delete products[id];
                delete kits[id];
            }
            this.omStock = {
                ...result,
                products: Object.assign(products, result.products),
                kits: Object.assign(kits, result.kits),
                upToDate: true,
            };
            return true;
        } catch (error) {
            // A sale never depends on this answer.
            console.warn("The stock of the products could not be read", error);
            this.omStock.upToDate = false;
            return false;
        } finally {
            clearTimeout(timeout);
        }
    },

    omFormatQuantity(quantity) {
        const unit = this.models["decimal.precision"].find((dp) => dp.name === "Product Unit of Measure");
        return formatFloat(quantity, { digits: [69, unit.digits], trailingZeros: false });
    },

    /**
     * The figure to show for a product, or for all its variants when the user chooses one. For a kit, how many the stock of its
     * components makes.
     */
    omGetProductStock(product) {
        const variants = product.isConfigurable()
            ? this.models["product.product"].filter(
                  (variant) => variant.raw.product_tmpl_id === product.raw.product_tmpl_id
              )
            : [product];
        let quantity = null;
        for (const variant of variants) {
            const data = this.omStock.products[variant.id];
            const components = this.omStock.kits[variant.id];
            if (data) {
                quantity = (quantity || 0) + data.shown;
            } else if (components?.length) {
                const kits = components.map(([id, perKit]) =>
                    perKit ? this.omStock.products[id].shown / perKit : Infinity
                );
                quantity = (quantity || 0) + Math.floor(Math.min(...kits) + 1e-6);
            }
        }
        return quantity;
    },
});
