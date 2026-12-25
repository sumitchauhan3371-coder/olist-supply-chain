"""Relay • Forecast review, stock allocation and delivery diagnostics."""
import pandas as pd
import streamlit as st

from src import ui
from src.dataset import load
from src.planning import forecast_history, performance, rank
from src.stock import allocate, costs, scenarios

BLUE = "#215F9B"
PAGES = ["Replenishment", "Demand forecast", "Delivery risk", "Sellers and routes", "Model results"]
page = ui.start("Relay", "Olist supply chain", PAGES,
                "Brazil · Historical study\n\n4 June to 26 August 2018\n\nStock scenario for 27 August", "📦")
study = load()
items = {p["category"]:p for p in study["plans"]}


def inventory():
    ui.title("Replenishment", "Choose an order quantity for each category. Stock, costs and capacity are simulation inputs.")
    with st.sidebar:
        weeks = st.slider("Weeks until next supply",1,4,1,key="weeks")
        stock = st.slider("Starting stock (%)",0,200,100,5,key="stock")
        shock = st.slider("Demand change (%)",-40,80,0,5,key="shock")
        margin = st.slider("Lost margin (%)",1,80,25,key="margin")
        carry = st.slider("Excess cost (%)",1,30,5,key="carry")
        limited = st.checkbox("Limit incoming units",key="limited")
        cap = st.number_input("Shared unit limit",0,15000,200,key="cap") if limited else None
    rows = allocate(study["plans"],cap,stock,shock,weeks,margin,carry)
    totals = pd.DataFrame(rows).set_index("category")
    ui.cards(("Order units",f"{totals.order.sum():,}"), ("On hand",f"{totals.stock.sum():,}"),
             ("Cost after order",f"R$ {totals.after.sum():,.0f}"),
             ("Simulated saving",f"R$ {totals.saving.sum():,.0f}"))
    shortfall = int((totals.requested-totals.order).sum())
    if shortfall:
        st.info(f"Capacity leaves {shortfall:,} units of the unconstrained plan unfilled. "
                "The next available slot goes to the unit with the largest expected cost reduction.")
    left,right=st.columns([1.2,1])
    with left, st.container(border=True):
        st.subheader("Order by category")
        ui.bars(totals.reset_index().rename(columns={"category":"Category","order":"Units"}),"Category","Units",BLUE)
    with right, st.container(border=True):
        st.subheader("Inspect a category")
        key=st.selectbox("Product category",list(items),index=3,key="category")
        row = totals.loc[key]
        st.metric("Recommended order", f"{int(row.order):,} units")
        st.write(f"Stockout frequency falls from **{row.stockout:.1%}** to **{row.residual:.1%}** "
                 f"across {25-weeks} demand scenarios." if row.stockout>row.residual else
                 f"Stockout frequency remains at **{row.stockout:.1%}** across {25-weeks} demand scenarios.")
        st.caption(f"Estimated cost in Brazilian reais falls from {row.cost:,.2f} to {row.after:,.2f}." if row.order else f"Estimated cost remains {row.after:,.2f} Brazilian reais.")
        target = st.number_input("Try a different order quantity",0,10000,int(row.order),
                                 key=f"trial_{key}_{int(row.order)}")
        sample=scenarios(items[key],weeks,shock)
        freq, _, amount=costs(sample,int(row.stock)+target,items[key]["price"],margin,carry)
        st.write(f"With {target:,} extra units, projected cost is **R$ {amount:,.2f}** "
                 f"and stockout frequency is **{freq:.1%}**.")
        st.caption("This trial examines one category in isolation. It ignores any shared limit.")
    view=totals[["stock","requested","order","target","stockout","residual","after","saving"]]
    view = view.rename(columns={"requested":"Requested", "stock":"On hand", "order":"Order",
                                "target":"Total stock", "stockout":"Before", "residual":"After",
                                "after":"Cost (R$)", "saving":"Saving (R$)"}).rename_axis("Category")
    st.dataframe(view.round(3),width="stretch")
    st.caption("Requested units assume no capacity limit. Before and after show the fraction of scenarios with a stockout.")
    ui.export(totals.reset_index(), "replenishment_plan", "Download plan")


def demand():
    ui.title("Demand forecast","Compare a rolling one-week ridge forecast with repeating the previous week’s sales.")
    category=st.sidebar.selectbox("Product category",["All"]+list(items))
    weeks=st.sidebar.slider("Weeks ending 26 August",1,12,12)
    weekly, wape, naive = forecast_history(study,None if category=="All" else category,weeks)
    ui.cards(("Actual units",f"{weekly.actual.sum():,}"),("Forecast units",f"{weekly.forecast.sum():,.0f}"),
             ("Ridge WAPE",f"{wape:.1%}"),("Prior week WAPE",f"{naive:.1%}"))
    chart=weekly.rename(columns={"week":"Week","actual":"Actual","forecast":"Ridge","naive":"Previous week"})
    ui.lines(chart, "Week", ["Actual","Ridge","Previous week"], [BLUE,ui.GOLD,ui.MUTED],dates=True,height=295)
    st.caption("Weighted absolute percentage error sums absolute misses by category before dividing by total actual demand. Lower is better.")
    st.dataframe(chart.round(1),width="stretch",hide_index=True)
    ui.export(weekly,"weekly_forecasts")


def delivery():
    ui.title("Delivery risk", "Change checkout information to see the corresponding historical risk group.")
    coef = study["model"]["coef"]
    origins = sorted(k[7:] for k in coef if k.startswith("origin="))
    dests = sorted(k[5:] for k in coef if k.startswith("dest="))
    a,b,c,d = st.columns(4)
    origin = a.selectbox("Origin state",origins,index=origins.index("SP"))
    dest = b.selectbox("Destination state",dests,index=dests.index("RJ"),key="dest")
    promise = c.number_input("Days promised",1,90,15)
    units = d.number_input("Items",1,100,1)
    price = a.number_input("Item value (R$)",0.,50000.,150.)
    freight = b.number_input("Freight (R$)",0.,10000.,25.)
    grams = c.number_input("Weight (g)",0,250000,1200)
    weekend = d.checkbox("Weekend checkout")
    score, group = rank(study,dict(origin=origin,dest=dest,promise=promise,units=units,price=price,
                                   freight=freight,grams=grams,weekend=weekend))
    region = next(x for x in study["destinations"] if x["state"]==dest)
    ui.cards(("Risk group",f"{group['band']} of 10"), ("Observed late rate",f"{group['late_rate']:.1%}"),
             ("Group size",f"{group['orders']:,}"), (f"{dest} late rate",f"{region['late']/region['orders']:.1%}"))
    st.info(f"Raw model score {score:.3f}. The model overestimates lateness. Use it for ranking and refer to observed rates for each group.")
    chart=pd.DataFrame(study["risk_deciles"]).rename(columns={"band":"Group","predicted":"Mean prediction","late_rate":"Observed"})
    ui.lines(chart,"Group",["Mean prediction","Observed"],[ui.MUTED,BLUE],pct=True)
    st.caption("Group 1 contains the highest scores. The chart is based on 17,671 delivered orders with a single seller.")
    ui.export(chart,"delivery_risk_groups")


def partners():
    ui.title("Sellers and routes","Find where late orders concentrate. Delivery outcomes can reflect both seller and carrier performance.")
    kind=st.sidebar.selectbox("Breakdown",["Sellers","Routes"])
    source="merchants" if kind=="Sellers" else "lanes"
    minimum=st.sidebar.slider("Minimum orders",1,200,10)
    result = performance(source, minimum)
    origin = st.sidebar.selectbox("Origin", ["All"] + sorted(result.origin.unique()))
    if origin != "All":
        result = result[result.origin == origin]
    label="seller" if source=="merchants" else "route"
    find=st.text_input("Filter results",placeholder="S0001" if label=="seller" else "SP to RJ")
    result=result[result[label].str.contains(find.strip(),case=False,regex=False)]
    if result.empty:
        st.info("No rows match. Clear the filter or lower the order minimum.")
        return
    ui.cards((kind,f"{len(result):,}"),("Orders",f"{result.orders.sum():,}"),
             ("Late orders",f"{result.late.sum():,}"),("Late rate",f"{result.late.sum()/result.orders.sum():.1%}"))
    st.subheader("Most late orders")
    ui.bars(result.head(10),label,"late",BLUE)
    st.dataframe(result.round(2),width="stretch",hide_index=True)
    ui.export(result,source)


def results():
    ui.title("Model results","Historical evaluation · 12 categories · 12 test weeks")
    metrics = study["metrics"]
    st.subheader("Demand error by method")
    st.dataframe(pd.DataFrame(study["models"]).round(4),hide_index=True,width="stretch")
    st.caption("Validation WAPE selected the forecasting method before testing. The test set contains 144 category-weeks.")
    st.subheader("Delivery ranking")
    ui.cards(("ROC AUC",f"{metrics['auc']:.3f}"),("Late deliveries",metrics["late"]),
             ("Found in top 10%",metrics["found"]),("Brier loss",f"{metrics['brier']:.3f}"))
    st.write(f"Mean estimated risk was {metrics['mean']:.1%}, while {metrics['late']/metrics['tested']:.1%} of orders arrived late. "
             f"The constant baseline had lower Brier loss ({metrics['baseBrier']:.3f}). Recalibration would be necessary for probability estimates.")
    st.caption("Recorded arrival and handoff dates are excluded from the prediction features.")


[inventory,demand,delivery,partners,results][PAGES.index(page)]()
