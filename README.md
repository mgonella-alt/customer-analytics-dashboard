# Customer & Bookings Analytics

*Business analytics · Customers (SQL-style join)*

1,200 customers joined to 1,500 travel bookings on customer_id: who the customers are, how many book, and where the booking value comes from.

**[Open the interactive dashboard](https://mgonella-alt.github.io/customer-analytics-dashboard/)** · [Findings deck (PDF)](deck/customer-analytics-dashboard-findings.pdf) · [PowerPoint](deck/customer-analytics-dashboard-findings.pptx)

![Dashboard screenshot](images/dashboard.png)

## At a glance

| Customers | Booked at least once | Booking value (GBP) | Value per customer |
|---|---|---|---|
| **1,200** | **72%** | **£1.62m** | **£1.3k** |

## Key findings

- 72% of customers have made at least one booking; 50% of those have booked again.
- Customers in Sweden generate the most booking value (£226.6k); Switzerland the least (£185.7k).
- Flight is the biggest travel type by value (47% of spend).
- Average value per customer ranges from £1.2k to £1.5k across age bands, so age doesn't predict spend much.
- All 1,500 bookings matched a customer record (0 orphans), so the join is clean.

## Data & method

- Left-joined customers to bookings aggregated per customer_id (pandas equivalent of SQL LEFT JOIN … GROUP BY).
- Bookings come in CHF, EUR, GBP, SEK; converted to GBP at fixed illustrative rates (GBP 1.0, EUR 0.86, SEK 0.075, CHF 0.89).
- Age banded with pd.cut; lead time = travel date − booking date.
- Country filter recomputes all KPIs and charts for that market.

**Source:** ecommerce_customers.csv + travel_bookings.csv

## Dashboard features

- KPI cards, 7 charts and a **country filter** that recomputes everything
- Hover tooltips, a table view for every chart, light/dark mode
- Colour-blind-safe palette, no dual axes, values formatted for reading

## Repository contents

```
index.html                 interactive dashboard (self-contained, Chart.js)
data/                      raw data used
analysis/                  Python: cleaning, metrics and dashboard build
deck/                      findings deck (.pptx and .pdf)
images/dashboard.png       screenshot
```

## Reproduce

```bash
pip install -r analysis/requirements.txt
python analysis/build.py      # rebuilds index.html from data/
```

## Tools

Python (pandas, NumPy) · Chart.js · PowerPoint (native, editable charts) · GitHub Pages

---
Michael Gonella · Data Analytics Portfolio
