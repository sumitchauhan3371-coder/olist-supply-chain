# Relay · Olist supply chain planner

**Python · Streamlit · SQLite**   |   [Run locally](#run-the-dashboard)   |   [Test results](https://github.com/sumitchauhan3371-coder/olist-supply-chain/actions/workflows/test.yml)

[Methods](docs/methods.md) · [Data sources](data/README.md) · [Power BI and Tableau](bi/README.md)

How many units should a marketplace have available before its next delivery, and which customer orders deserve an early check? Relay uses Olist's historical Brazilian marketplace data to answer both questions. It combines weekly demand forecasting, a stock simulator, order risk scoring and seller performance analysis.

![Demand by week and weighted forecast errors for ridge regression and a previous-week baseline](docs/demand.svg)

## Explore the planner

- **Replenishment** starts with 428 units across 12 categories. Cap incoming units at 200 to see the plan that minimises expected costs within that shared limit. Compare a different quantity in any category.
- **Demand forecast** compares the selected model with a previous-week baseline. Choose one category or narrow the test window to inspect the difference.
- **Delivery risk** uses the origin, destination, time promised, freight, value, weight, item count and weekend status. Historical rates show how the score groups performed.
- **Sellers and routes** ranks sellers and state pairs by late-order volume. Adjust the minimum sample size and download the filtered data.
- **Model results** shows validation and test errors alongside limits on how to interpret the scores.

## Run the dashboard

Use Python 3.12. Download the ZIP from **Code**, extract it and open a terminal in the directory containing `app.py`. On Windows, run these commands in PowerShell.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

For macOS or Linux, use `python3.12 -m venv .venv` and replace `.venv\Scripts\python` with `.venv/bin/python`. Once installed, the app reads the bundled snapshot locally. No account, API key or data download is needed to explore it. Stop the server with Ctrl+C.

## Export the data

Run `python -m src.dataset` from the project folder to export eight tables covering demand, model comparisons, delivery performance and inventory. The command works offline and replaces matching CSV files in `exports/`. On Windows, use `.venv\Scripts\python -m src.dataset`.

## Verify the results

Run in the same environment. On Windows, substitute `.venv\Scripts\python` for `python` below.

```bash
python verify.py
python -m unittest discover -s tests -v
```

### Browser test

GitHub Actions checks the chart at desktop and phone widths and verifies the downloaded CSV row count. To repeat the check with Chrome installed, run `python -m pip install playwright==1.56.0` and then `python tests/browser_check.py` with port 8501 free.

The tests rescore 17,671 orders, check 1,296 individual inventory scenarios by exhaustive search and compare the shared-capacity solution with all splits between two categories at 101 capacity levels.

## What the data shows

| Question | Result on 4 June – 26 August 2018 |
| --- | --- |
| How well did weekly forecasts work? | Across 144 category-weeks and 14,301 requested units, ridge regression had 23.7% weighted absolute percentage error. Repeating last week had 26.1%. |
| Did risk ranking help? | The highest-scoring 1,768 of 17,671 delivered single-seller orders contained 147 of the 669 late deliveries. That is 2.20 times the late rate of a random selection in expectation. |
| How reliable were the probabilities? | Mean predicted risk was 10.8% versus a 3.8% actual late rate. The interface reports the observed share within each score group. |
| Where should an analyst investigate? | São Paulo received 405 of 669 late deliveries across 8,134 orders. Start with its high-volume routes. Review the promised window and carrier handoff before assigning responsibility. |
| Which sellers are represented? | 1,758 sellers have test orders. The interactive scorecard includes 395 with at least ten orders each. Export the complete table with the CSV command below. |

## A worked inventory scenario

As of 27 August 2018, the one-week forecast across the selected categories is 907 units. The default scenario assumes 770 units in stock, a lost contribution of 25% of item price per unmet unit and an excess charge of 5% per leftover unit.

The estimated cost falls from R$4,462 to R$1,875 when 428 units are added immediately. The resulting **R$2,587 is a simulated difference**. The source contains neither actual inventory balances nor measured savings. Changing coverage, demand or cost assumptions changes the decision. Category totals help plan capacity. Real purchasing requires SKU-level balances, lead times and supplier constraints.

## Repository guide

| Location | Contents |
| --- | --- |
| [src](src) | Data joins, forecasting, delay model, cost optimiser and shared capacity allocation |
| [SQL](sql/analysis.sql) | SQLite views for sellers, routes, destination states, score groups and forecast error |
| [Database](data/relay.sqlite) | Feature and result tables with pseudonymous seller keys. Customer IDs and addresses are omitted. |
| [Study](data/study.json) | Delivery model, test results and stock planning inputs |
| [BI](bi) | Editable Power BI Desktop project, packaged Tableau workbook and their generators |
| [Tests](tests) | Dashboard tests and exhaustive inventory comparisons |

## Rebuild from source

Use the training dependencies to refit on the six pinned input files. The rebuild verifies the source hashes. Back up any manual changes to the BI projects first.

```bash
python -m pip install -r requirements-train.txt
python -m src.build
python -m docs.report
python verify.py --full
```

Use `python -m src.build --render-only` to regenerate the BI projects from the bundled snapshot or `--analysis-only` to skip the reports.

**Attribution.** Independent educational project based on [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Data and adaptations are credited to Olist and shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). This historical study is unaffiliated with Olist.
