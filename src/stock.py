"""Inventory planning with a discrete distribution of historical forecast errors."""
from bisect import bisect_right
import math


def scenarios(item, weeks=1, shock=0):
    if type(weeks) is not int or type(shock) is not int or not (1 <= weeks <= 4 and -40 <= shock <= 80):
        raise ValueError("Check the coverage period and demand adjustment")
    errors = item["errors"]
    blocks = [sum(errors[i:i + weeks]) for i in range(len(errors) - weeks + 1)]
    mid = sum(blocks)/len(blocks)
    return sorted(max(0, math.floor((item["forecast"]*weeks + v - mid)*(1+shock/100) + .5)) for v in blocks)


def costs(demand, stock, price, margin, carry):
    shortage = sum(max(0, d-stock) for d in demand)/len(demand)
    excess = sum(max(0, stock-d) for d in demand)/len(demand)
    return (sum(d > stock for d in demand)/len(demand), shortage*price*margin/100,
            (shortage*margin + excess*carry)*price/100)


def plan(item, stock=None, shock=0, weeks=1, margin=25, carry=5):
    stock = item["stock"] if stock is None else stock
    if not all(type(x) is int for x in (stock, margin, carry)):
        raise ValueError("Use whole numbers")
    if not (0 <= stock <= 10000 and 1 <= margin <= 80 and 1 <= carry <= 30):
        raise ValueError("Scenario outside supported bounds")
    demand = scenarios(item, weeks, shock)
    # The first empirical quantile at the critical fractile minimises expected cost.
    pos = (margin*len(demand) + margin + carry - 1)//(margin + carry) - 1
    target = max(stock, demand[pos])
    pre = costs(demand, stock, item["price"], margin, carry)
    post = costs(demand, target, item["price"], margin, carry)
    return dict(category=item["category"], coverage=weeks, stock=stock, order=target-stock,
                target=target, stockout=pre[0], residual=post[0], lost_margin=pre[1],
                cost=pre[2], after=post[2], saving=pre[2]-post[2])


def allocate(items, capacity=None, stock_pct=100, shock=0, weeks=1, margin=25, carry=5):
    """Optimise total cost with a shared unit cap and equal space per unit.

    Within each category each successive unit has weakly lower value. Sorting
    marginal savings gives an exact allocation for a single integer unit cap.
    """
    if capacity is not None and (type(capacity) is not int or capacity < 0):
        raise ValueError("Capacity must be a nonnegative integer")
    if type(stock_pct) is not int or not 0 <= stock_pct <= 200:
        raise ValueError("Stock must be between 0% and 200%")
    rows, samples, gains = [], [], []
    for i, item in enumerate(items):
        start = (item["stock"]*stock_pct + 50)//100
        row = plan(item, start, shock, weeks, margin, carry)
        rows.append(row)
        sample = scenarios(item, weeks, shock)
        samples.append(sample)
        for level in range(start, row["target"]):
            covered = bisect_right(sample, level)
            gain = (margin*(len(sample)-covered)-carry*covered)*item["price"]/(100*len(sample))
            if gain > 0:
                gains.append((gain, i))
    assigned = [0]*len(items)
    for _, index in sorted(gains, key=lambda pair: -pair[0])[:capacity]:
        assigned[index] += 1
    for row, item, sample, qty in zip(rows, items, samples, assigned):
        target = row["stock"] + qty
        residual, _, after = costs(sample, target, item["price"], margin, carry)
        row.update(requested=row["order"], order=qty, target=target,
                   residual=residual, after=after, saving=row["cost"]-after)
    return rows
