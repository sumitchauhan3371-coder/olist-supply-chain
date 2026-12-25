"""Plot the saved Olist backtest without needing the original order files."""
import csv
from datetime import date
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with (root/"outputs/weekly_forecast.csv").open() as f:
    rows = list(csv.DictReader(f))
with (root/"outputs/models.csv").open() as f:
    errors = {r["model"]: float(r["test"]) for r in csv.DictReader(f)}
svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="410" viewBox="0 0 1100 410">
<title>Weekly Olist demand compared with one-week-ahead forecasts</title>
<rect width="1100" height="410" rx="16" fill="#11273D"/>
<g font-family="Arial, sans-serif" fill="white">
<text x="40" y="47" font-size="25" font-weight="bold">Weekly unit demand across 12 categories</text>
<text x="40" y="78" font-size="16" fill="#C6D6E8">June to August 2018 · rolling one-week forecasts</text>
<line x1="477" y1="72" x2="510" y2="72" stroke="#62E0CE" stroke-width="4"/><text x="521" y="78" font-size="16">Actual</text>
<line x1="608" y1="72" x2="641" y2="72" stroke="#FFB662" stroke-width="4"/><text x="652" y="78" font-size="16">Forecast</text>''']
def xy(i,value):
    return 91+i*58, 343-value/1800*226
for value in range(0,1801,450):
    _,y=xy(0,value)
    svg.append(f'<path d="M91 {y}h638" stroke="#34516A"/><text x="78" y="{y+5}" text-anchor="end" font-size="15" fill="#C6D6E8">{value:,}</text>')
for i, row in enumerate(rows):
    if i%2==0 or i==len(rows)-1:
        x,_=xy(i,0)
        label=date.fromisoformat(row["week"]).strftime("%d %b")
        svg.append(f'<text x="{x}" y="377" text-anchor="middle" font-size="14" fill="#C6D6E8">{label}</text>')
for key,color in [("actual","#62E0CE"),("forecast","#FFB662")]:
    points=[xy(i,float(r[key])) for i,r in enumerate(rows)]
    path=" ".join(f"{x},{y:.1f}" for x,y in points)
    svg.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="4"/>')
    for x,y in points:
        svg.append(f'<circle cx="{x}" cy="{y:.1f}" r="4" fill="{color}"/>')
svg.append(f"""<rect x="786" y="113" width="276" height="231" rx="14" fill="#1D3952"/>
<text x="812" y="151" font-size="16" fill="#C6D6E8">Test error (WAPE)</text>
<text x="812" y="211" font-size="46" font-weight="bold">{errors['Ridge regression']:.1%}</text>
<text x="812" y="242" font-size="19" fill="#FFB662">Ridge regression</text>
<text x="812" y="289" font-size="16" fill="#C6D6E8">Previous week baseline</text>
<text x="812" y="320" font-size="24">{errors['Previous week']:.1%}</text></g></svg>""")
(root/"docs/demand.svg").write_text("\n".join(svg), encoding="utf8")
