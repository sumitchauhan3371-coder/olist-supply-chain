"""Backtest and delivery calculations for the Relay dashboard."""
import json
import math
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"


def load():
    return json.loads((OUT/"study.json").read_text(encoding="utf8"))


def forecast_history(study, category=None, weeks=12):
    if type(weeks) is not int or not 1 <= weeks <= 12:
        raise ValueError("Use one to twelve weeks")
    frame = pd.DataFrame(study["demand"])
    if category is not None:
        frame = frame[frame.category == category]
    frame = frame[frame.week.isin(sorted(frame.week.unique())[-weeks:])]
    total = frame.actual.sum()
    if not total:
        raise ValueError("No demand for this selection")
    weekly = frame.groupby("week")[["actual", "forecast", "naive"]].sum().reset_index()
    # Compute errors before aggregation to avoid offsetting misses across categories.
    return (weekly, frame.error.sum()/total, (frame.actual-frame.naive).abs().sum()/total)


def rank(study, order):
    coeff = study["model"]["coef"]
    origin, destination = "origin="+order["origin"], "dest="+order["dest"]
    if origin not in coeff or destination not in coeff:
        raise ValueError("Route is outside model coverage")
    for key in ("promise","units","price","grams","freight"):
        value = order[key]
        if not math.isfinite(value) or value < (1 if key in ("promise","units") else 0):
            raise ValueError(f"Invalid {key}")
    if order["weekend"] not in (0,1):
        raise ValueError("Weekend flag must be 0 or 1")
    days = order["promise"]
    features = dict(local=int(order["origin"] == order["dest"]), promise=days/10,
                    short=min(days-10,0)/10, long=max(days-25,0)/10,
                    value=math.log1p(order["price"]), weight=math.log1p(order["grams"]/1000),
                    freight=math.log1p(order["freight"]), units=math.log1p(order["units"]),
                    weekend=int(order["weekend"]))
    z = study["model"]["intercept"]+coeff[origin]+coeff[destination]
    z += sum(coeff[k]*v for k,v in features.items())
    risk = 1/(1+math.exp(-z))
    bands = study["risk_deciles"]
    group = next((g for g in bands if risk+1e-12 >= g["threshold"]), bands[-1])
    return risk, group


def performance(kind, minimum, origin="All"):
    if kind not in ("lanes","merchants"):
        raise ValueError("Unknown breakdown")
    frame = pd.read_csv(OUT/f"{kind}.csv")
    frame = frame[frame.orders >= minimum].copy()
    if origin != "All":
        frame = frame[frame.origin == origin]
    frame["late_pct"] = 100*frame.late/frame.orders
    if kind == "merchants":
        frame["handoff_miss_pct"] = 100*frame.missed/frame.tracked.where(frame.tracked > 0)
        frame["mean_days"] = frame.transit/frame.orders
    else:
        frame["route"] = frame.origin + " to " + frame.dest
    return frame.sort_values(["late","orders"], ascending=False)
