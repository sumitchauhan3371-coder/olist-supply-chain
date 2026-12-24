# Data sources and scope

Source credit goes to **Olist** for the [Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). The six CSVs were read from [this pinned copy](https://github.com/tunguyenn99/ecommerce-data-modeling/tree/63401c2739ae42dd9bbfa7e20227fe7b7de725a3/dataset). Use the [SHA-256 manifest](sources.json) to identify the exact inputs. Derived data in this educational project is shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Changes include filtering, translation, weekly aggregation, pseudonymous seller labels, predictions and simulated plans.

| File | Use |
| --- | --- |
| olist_orders_dataset.csv | 99,441 orders. Purchase, estimated arrival, carrier handoff and customer delivery dates |
| olist_order_items_dataset.csv | 112,650 items. Product, seller, price, freight and dispatch deadline |
| olist_customers_dataset.csv | Destination state only after joining |
| olist_products_dataset.csv | Product category and weight |
| product_category_name_translation.csv | Portuguese-to-English category mapping |
| olist_sellers_dataset.csv | Seller origin state |

The public source is a historical snapshot. Relay derives three distinct quantities.

- **Demand** counts order items by purchase week, including items later cancelled. This approximates requests and omits demand that never became an order.
- **Delivery performance** counts completed single-seller orders across all categories, once per order. Cancelled and undelivered orders fall outside this conditional outcome. A delivery after the estimated calendar date counts as late.
- **Inventory** consists of hypothetical, editable business inputs. Olist did not supply starting stock, replenishment frequency, margin or carrying costs. Marketplace sellers serve as a proxy for supply partners. Incoming supplier purchase orders are unavailable.

The repository excludes raw files, buyer identifiers, seller names and addresses. Run the build to populate the ignored `data/raw` directory or pass `--raw PATH` to a directory containing the unmodified inputs.
