# Relay · Olist supply chain planner

[Open the private dashboard](https://relay-olist-sc3371.rationalcress128.chatgpt.site) · [Methods](docs/methods.md) · [Data sources](data/README.md) · [Power BI and Tableau](bi/README.md)

How many units should a marketplace have available before its next delivery, and which customer orders deserve an early check? Relay uses Olist's historical Brazilian marketplace data to answer both questions. It combines weekly demand forecasting, a stock simulator, order risk scoring and seller performance analysis.

## Run without writing code

1. Choose **Code → Download ZIP**. On Windows, right-click the ZIP and choose **Extract All**.
2. Double-click **index.html**. The planner, scoring model, charts and exports run offline in Chrome or Edge. No Python installation, account or API key is required for the offline app.
3. Select **Health & beauty**. Move **Weeks until next supply** from 1 to 2. The suggested top-up changes from 65 to 251 units. Click the category name to see the scenarios behind the recommendation.
4. Open **Delivery risk** and change the destination from Rio de Janeiro to São Paulo. Review the historical late rate for each score group. Open **Sellers** to compare dispatch and arrival measures.
5. Choose **Export CSV** to save the current view. **Models** shows the evaluation periods, baseline errors and limitations.

## What the data shows

| Question | Result on 4 June – 26 August 2018 |
| --- | --- |
| How well did weekly forecasts work? | Across 144 category-weeks and 14,301 requested units, ridge regression had 23.7% weighted absolute percentage error. Repeating last week had 26.1%. |
| Did risk ranking help? | The highest-scoring 1,768 of 17,671 delivered single-seller orders contained 147 of the 669 late deliveries. That is 2.20 times the late rate of a random selection in expectation. |
| How reliable were the probabilities? | Mean predicted risk was 10.8% versus a 3.8% actual late rate. The interface reports the observed share within each score group. |
| Where should an analyst investigate? | São Paulo received 405 of 669 late deliveries across 8,134 orders. Start with its high-volume routes. Review the promised window and carrier handoff before assigning responsibility. |
| Which sellers are represented? | 1,758 sellers have test orders. The interactive scorecard includes 395 with at least ten orders each. The full aggregate is available in the CSV. |

## A worked inventory scenario

As of 27 August 2018, the one-week forecast across the selected categories is 907 units. The default scenario assumes 770 units in stock, a lost contribution of 25% of item price per unmet unit and an excess charge of 5% per leftover unit.

The estimated cost falls from R$4,462 to R$1,875 when 428 units are added immediately. The resulting **R$2,587 is a simulated difference**. The source contains neither actual inventory balances nor measured savings. Changing coverage, demand or cost assumptions changes the decision. Category totals help plan capacity. Real purchasing requires SKU-level balances, lead times and supplier constraints.

## Repository guide

| Location | Contents |
| --- | --- |
| [src](src) | Data joins, forecasting, delay model, cost optimiser and browser app |
| [SQL](sql/analysis.sql) | SQLite views for sellers, routes, destination states, score groups and forecast error |
| [Database](outputs/relay.sqlite) | Feature and result tables with pseudonymous seller keys. Customer IDs and addresses are omitted. |
| [Outputs](outputs) | Eight CSV extracts and the browser data package |
| [BI](bi) | Editable Power BI Desktop project, packaged Tableau workbook and their generators |
| [Tests](tests) | Browser maths checks and exhaustive inventory comparisons |

## Verify the included files

From the extracted folder on Windows run the following commands. The first uses only Python's standard library. The second also uses Node.js 20 or later to check all 17,671 risk scores and 1,296 inventory scenarios. No raw downloads are required.

```powershell
py verify.py
py verify.py --full
```

## Rebuild from the sources

Use Python 3.11 or 3.12. The first rebuild requires a connection to the pinned CSV mirror. The script checks file hashes before parsing. Save any manual changes to the generated files separately.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build.py
.\.venv\Scripts\python.exe verify.py --full
```

For macOS or Linux use `python3 -m venv .venv` and the interpreter `.venv/bin/python`. The option `build.py --render-only` regenerates the dashboard and desktop reports from the existing study snapshot. The option `--analysis-only` updates just the model and datasets. See [validation details](docs/methods.md).

**Attribution.** Independent educational project based on [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Data and adaptations are credited to Olist and shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). This historical study is unaffiliated with Olist.
