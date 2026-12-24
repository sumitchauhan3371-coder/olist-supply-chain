-- Dashboard marts. All delivery statistics count orders once.
CREATE VIEW destinations AS
 SELECT dest AS state,count(*) AS orders,sum(target) AS late,
        sum(flag) AS flagged,sum(caught) AS caught,sum(risk) AS expected,
        sum(days) AS transit,sum(price) AS value
 FROM orders GROUP BY dest;
CREATE VIEW merchants AS
 SELECT seller,origin,count(*) AS orders,sum(target) AS late,
        sum(handoffs) AS tracked,sum(missed) AS missed,sum(price) AS value,
        sum(days) AS transit
 FROM orders GROUP BY seller,origin;
CREATE VIEW weekly_forecast AS
 SELECT week,sum(actual) AS actual,sum(forecast) AS forecast,
        sum(error)/sum(actual) AS wape,sum(abs(naive-actual))*1.0/sum(actual) AS naive_wape
 FROM demand GROUP BY week;
CREATE VIEW lanes AS
 SELECT origin,dest,count(*) AS orders,sum(target) AS late,avg(days) AS mean_days,
        avg(promise) AS promised_days,avg(risk) AS mean_risk
 FROM orders GROUP BY origin,dest;
CREATE VIEW risk_deciles AS
 WITH ranked AS (SELECT *,ntile(10) OVER (ORDER BY risk DESC,rowid) AS band FROM orders)
 SELECT band,count(*) AS orders,sum(target) AS late,avg(target) AS late_rate,
        min(risk) AS threshold, avg(risk) AS predicted FROM ranked GROUP BY band;

