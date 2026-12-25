# Model and decision notes

## Timing

| Stage | Period | Use |
| --- | --- | --- |
| Demand history | 2 Jan 2017 – 11 Mar 2018 | Select 12 largest product categories and initialise lags |
| Validation | 12 Mar – 3 Jun 2018 | Select the demand method |
| Test | 4 Jun – 26 Aug 2018 | Backtest 12 weekly forecasts and score deliveries |
| Scenario | 27 Aug 2018 | Form a new forecast and simulate a replenishment decision |

Weeks begin on Monday. The analysis excludes the last partial week and sparse tail. Orders near the end of any historical extract may still be undercounted. No inference about current demand is intended.

## Weekly forecasting

The pipeline retains zero-demand category weeks. At each weekly origin it compares the previous week, trailing means of four and eight weeks, and pooled ridge regression. Regression inputs are the four prior observations, trailing means and category indicators scaled by ten. The ridge penalty is 1,500. At each origin, the training sample expands through the preceding week. The selected algorithm stays fixed after validation, while its coefficients update. This is a rolling one-week test, so later forecasts can use earlier realised test weeks.

Weighted absolute percentage error (WAPE) is the sum of absolute category-week errors divided by total actual units. Taking the error of the grand total instead would let offsetting mistakes cancel. The `models` table in [the database](../data/relay.sqlite) contains the benchmark scores. The last week had 780 units against a forecast of 1,314. Check source completeness, promotions and operational disruptions before acting on the decline.

## Inventory optimisation

Each category acts as one interchangeable pool. The initial stock is 85% of its next forecast rounded to units, and the stock slider scales that amount. The planner assumes the top-up is available now. The coverage slider gives the number of weeks until another supply opportunity. The unconstrained plan assumes no fixed order fee or minimum lot. The optional capacity limit counts units across all categories.

For a coverage window of h weeks, take all consecutive blocks of h errors from the 24 validation and test weeks. Sum each block, subtract the average block sum, add h times the one-week forecast and multiply by the demand shock factor. Round to whole units with a zero floor. This yields 25 minus h equally weighted scenarios. Dependence, selection on validation errors and limited history make these sensitivity scenarios, not calibrated future probabilities.

For any proposed stock level S and each scenario demand D, estimate cost as

```text
median item price × (margin × max(D − S, 0) + excess charge × max(S − D, 0))
```

Percentages are entered as fractions. The excess charge applies once at the end of the coverage period. Choose the smallest stock quantity at the empirical quantile margin / (margin + excess charge), subject to existing stock. The order is the positive difference between that choice and starting stock. Stockout risk counts scenarios where demand exceeds stock. Lost margin at risk excludes overage. Savings compare the expected total cost before and after replenishment. Results are in Brazilian reais and exclude purchase funding costs.

The Python validation independently searches all feasible integer stock levels up to the maximum scenario demand. Above this point additional units can only increase cost.

### Shared receiving capacity

Each unit takes one slot. For a category with current stock level S, the next unit avoids the lost margin in scenarios above S and adds the excess charge in all other scenarios. Its expected benefit can only fall as stock rises. Rank all positive marginal benefits across categories, allocate up to the unit cap and stop when no remaining unit helps. This is exact under the equal-space, independent-cost assumption. Unequal carton sizes or a spending constraint would require a different optimiser.

## Delivery and sellers

The logistic classifier uses 64,271 historical orders. Training purchases must precede the first test day by over 60 days. Both delivery and promised dates must already be known before the test. The 17,671 test outcomes use the same delivered, single-seller restrictions. The 60-day gap is a training safeguard only.

Inputs include seller and destination state, same-state indicator, promised days with two hinge terms, log-transformed item value, freight, weight and quantity, and weekend purchase. Actual arrival, carrier timing and historic seller outcomes never enter the model. The complete coefficients are included in [study.json](../data/study.json).

ROC AUC was 0.694. The highest-scoring tenth included 147 late orders, giving 8.3% precision and 22.0% recall. The average raw probability exceeded observed lateness. Its Brier score (0.0439) was worse than predicting the historical training rate (0.0382). Use the ranking for triage and recalibrate before probability-based decisions. The simulator uses observed test decile rates for context. These are descriptive, not independently validated future probabilities.

A late carrier handoff uses the earliest item shipping deadline and the calendar date the carrier received the order. An arrival miss can reflect a carrier problem, a seller problem or an aggressive promise. The seller screen requires ten orders. Inspect order count before comparing rates. The tile grid represents Brazil’s 26 states and Federal District schematically. Areas with fewer than 50 orders are shaded separately.

## Validation boundary

The offline checks reconcile SQL, dashboard inputs, model outcomes, report bindings, embedded data, forecast windows and inventory calculations. Power BI files were checked against Microsoft report schemas and Tableau was opened with the Python Document API. Native DAX, Power Query and Tableau rendering still need a desktop check.
