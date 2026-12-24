# Open the reports

Extract the archive to a short folder such as `C:\Relay`. Keep the files and subfolders together. Both reports embed their input. No database connection is required.

## Power BI Desktop

Open [Relay.pbip](PowerBI/Relay.pbip) in current Power BI Desktop on Windows. Select **Home → Refresh**. If Windows does not associate PBIP files with Desktop, open [definition.pbir](PowerBI/Relay.Report/definition.pbir) through Desktop. Keep the sibling report and semantic model directories in place.

- **Demand and inventory** shows 14,301 actual units, 23.7% WAPE and 428 units to order in the default scenario. Select a category to inspect its history.
- **Delivery risk** shows 17,671 orders, of which 669 arrived late. Filter by SP for 8,134 orders with 405 late arrivals. The review cutoff is the global top tenth and stays fixed when filtering.

## Tableau Desktop

Open [Relay.twbx](Tableau/Relay.twbx) directly. The workbook contains the data. Leave it packaged.

- **Demand forecast** uses a Weeks to show slider. Change it from 12 to 4 and verify 5,336 units ordered. The 27 August replenishment plan is fixed in this report.
- **Delivery risk** always shows all 12 weeks of the shipment test. Check the 3.8% overall late rate and 147 late orders in the review list.

## Data layout

The same extract contains 144 category-week rows (age 1–12) and 27 destination aggregates (age 13). An age of one denotes the most recent test week. The hypothetical 27 August inventory plan is attached once per category to that row. Delivery metrics use only age 13. To change the simulated plan use the web or offline application.

Run `python bi/verify_bi.py` from the root to compare both packages with SQLite. These checks validate structure and values. Native desktop rendering remains to be checked. Back up edits before regenerating files.
