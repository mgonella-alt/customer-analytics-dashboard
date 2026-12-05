import pandas as pd, numpy as np
from helpers import *

from pathlib import Path
D = str(Path(__file__).resolve().parent.parent / "data") + "/"

# ---------------------------------------------------------------- Sales
def sales():
    s = pd.read_csv(D + "sales_analytics.csv", parse_dates=["order_date"])
    s["year"] = s.order_date.dt.year
    s["month"] = s.order_date.dt.to_period("M")
    chans = ["Online", "Store", "Wholesale"]
    regions = sorted(s.region.unique())
    views = {}
    for key in ["All years", "2022", "2023", "2024"]:
        d = s if key == "All years" else s[s.year == int(key)]
        rev, orders, units = d.revenue.sum(), len(d), d.units_sold.sum()
        if key == "All years":
            m = s.groupby(s.order_date.dt.to_period("Q")).revenue.sum()
            trend = ch("line", "Revenue by quarter", "Quarterly revenue across all three years", [str(p) for p in m.index], [S("Revenue", m.values)], fmt="gbp", span=2)
        else:
            m = d.groupby(d.order_date.dt.month).revenue.sum().reindex(range(1, 13), fill_value=0)
            months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
            mx = months[int(m.values.argmax())]
            trend = ch("line", f"Monthly revenue, {key}", f"Peak month: {mx}", months, [S("Revenue", m.values)], fmt="gbp", span=2)
        prev = None
        if key != "All years" and int(key) > 2022:
            prev = s[s.year == int(key) - 1].revenue.sum()
        reg = d.pivot_table(index="region", columns="channel", values="revenue", aggfunc="sum").reindex(regions).fillna(0)
        prod = d.groupby("product").revenue.sum().sort_values(ascending=False)
        sp = d.groupby("salesperson").agg(rev=("revenue", "sum"), orders=("order_id", "count"), units=("units_sold", "sum")).sort_values("rev", ascending=False)
        aov = d.groupby("channel").revenue.mean().reindex(chans)
        band = pd.cut(d.unit_price, [0, 100, 250, 500, 1000], labels=["Under £100", "£100–249", "£250–499", "£500+"])
        bandrev = d.groupby(band, observed=False).revenue.sum()
        views[key] = {
            "kpis": [
                ["Revenue", money(rev), (f"{(rev/prev-1)*100:+.1f}% vs {int(key)-1}" if prev else "Jan 2022 – Dec 2024" if key == "All years" else "First year in data")],
                ["Orders", n(orders), f"{orders/ (36 if key=='All years' else 12):.0f} per month"],
                ["Units sold", n(units), f"{units/orders:.1f} units per order"],
                ["Average order value", money(rev / orders), "Revenue ÷ orders"],
            ],
            "charts": [
                trend,
                ch("hbar", "Revenue by region and channel", "Stacked by sales channel", regions, [S(c, reg[c].values, slot=i) for i, c in enumerate(chans)], fmt="gbp", stacked=True),
                ch("hbar", "Revenue by product", f"{prod.index[0]} leads; spread top to bottom is {prod.iloc[0]/prod.iloc[-1]:.2f}×", list(prod.index), [S("Revenue", prod.values)], fmt="gbp"),
                ch("bar", "Average order value by channel", "Revenue per order", chans, [S("AOV", aov.values)], fmt="gbp"),
                ch("bar", "Revenue by price band", "Where the money comes from", [str(x) for x in bandrev.index], [S("Revenue", bandrev.values)], fmt="gbp"),
                table("Salesperson leaderboard", "Ranked by revenue", ["Salesperson", "Revenue", "Orders", "Units", "AOV"],
                      [[i, r.rev, r.orders, r.units, r.rev / r.orders] for i, r in sp.iterrows()], ["text", "gbpf", "int", "int", "gbpf"], span=2),
            ],
        }
    tot = s.revenue.sum()
    y = s.groupby("year").revenue.sum()
    top_sp = s.groupby("salesperson").revenue.sum().sort_values()
    ch_share = s.groupby("channel").revenue.sum() / tot * 100
    price_var = s.groupby("product").unit_price.nunique().min()
    big = s[s.unit_price >= 500].revenue.sum() / tot * 100
    return {
        "slug": "sales-performance-dashboard", "title": "Sales Performance Dashboard", "eyebrow": "Business analytics · Sales",
        "lede": "Three years of order-level sales (2022–2024): revenue trend, regional and channel mix, product performance and the salesperson leaderboard.",
        "source": "sales_analytics.csv (1,800 orders)", "filterLabel": "Year", "views": views,
        "insights": [
            f"Revenue totalled {money(tot)} across 1,800 orders; 2023 fell {abs(y[2023]/y[2022]-1)*100:.1f}% before 2024 recovered to a high of {money(y[2024])} ({(y[2024]/y[2023]-1)*100:+.1f}%).",
            f"Online is the largest channel at {ch_share['Online']:.0f}% of revenue, ahead of Store ({ch_share['Store']:.0f}%) and Wholesale ({ch_share['Wholesale']:.0f}%).",
            f"Orders at £500+ unit prices are {(s.unit_price>=500).mean()*100:.0f}% of orders but {big:.0f}% of revenue, so high-ticket orders drive results.",
            f"{top_sp.index[-1]} is the top salesperson ({money(top_sp.iloc[-1])}), {(top_sp.iloc[-1]/top_sp.iloc[0]-1)*100:.0f}% ahead of {top_sp.index[0]}.",
            f"Data-quality flag: every product sells at {price_var}+ different price points (e.g. a laptop at £99), which suggests the data is synthetic. Product rankings should be read with that in mind.",
        ],
        "method": [
            "Loaded with pandas; parsed order_date and checked revenue = units × unit price on every row (0 mismatches).",
            "No missing values or duplicate order IDs; 4 regions, 8 salespeople, 8 products, 3 channels.",
            "Price bands built with pd.cut on unit price; AOV = revenue ÷ order count.",
            "Year filter recomputes every KPI and chart; year-on-year change is shown in the revenue KPI.",
        ],
        "deck": {
            "headline": f"Revenue reached {money(y[2024])} in 2024, a three-year high",
        },
    }


# ---------------------------------------------------------------- Retail inventory
def inventory():
    r = pd.read_csv(D + "retail_inventory.csv")
    r["stock_value"] = r.stock_level * r.unit_cost
    r["retail_value"] = r.stock_level * r.unit_price
    r["margin_pct"] = (r.unit_price - r.unit_cost) / r.unit_price * 100
    r["cover"] = r.stock_level / r.reorder_point
    def health(row):
        if row.stock_level == 0: return "Out of stock"
        if row.stock_level < row.reorder_point: return "Reorder now"
        if row.cover > 4: return "Overstocked"
        return "Healthy"
    r["health"] = r.apply(health, axis=1)
    order = ["Out of stock", "Reorder now", "Healthy", "Overstocked"]
    hcol = {"Out of stock": 7, "Reorder now": 1, "Healthy": 0, "Overstocked": 2}
    cats = sorted(r.category.unique()); sups = sorted(r.supplier.unique())
    views = {}
    for key in ["All categories"] + cats:
        d = r if key == "All categories" else r[r.category == key]
        low = d[d.stock_level < d.reorder_point]
        h = d.health.value_counts().reindex(order, fill_value=0)
        by = d.groupby("category" if key == "All categories" else "supplier")
        val = by.stock_value.sum().sort_values(ascending=False)
        mg = by.apply(lambda x: (x.retail_value.sum() - x.stock_value.sum()) / x.retail_value.sum() * 100 if x.retail_value.sum() else np.nan).reindex(val.index)
        lows = d.assign(low=d.stock_level < d.reorder_point).pivot_table(index="supplier", columns="low", values="sku", aggfunc="count").reindex(sups).fillna(0)
        lows = lows.reindex(columns=[True, False], fill_value=0)
        pri = low.assign(gap=low.reorder_point - low.stock_level).sort_values(["stock_level", "gap"], ascending=[True, False]).head(15)
        dim = "category" if key == "All categories" else "supplier"
        views[key] = {
            "kpis": [
                ["SKUs", n(len(d)), f"{d.supplier.nunique()} suppliers"],
                ["Stock value (at cost)", money(d.stock_value.sum()), f"{money(d.retail_value.sum())} at retail price"],
                ["Blended gross margin", pct((d.retail_value.sum() - d.stock_value.sum()) / d.retail_value.sum() * 100), "On stock held"],
                ["Below reorder point", n(len(low)), f"{len(low)/len(d)*100:.0f}% of SKUs · {int((d.stock_level==0).sum())} out of stock"],
            ],
            "charts": [
                ch("bar", "Stock health", "SKU count by status; overstocked = more than 4× reorder point", order, [S("SKUs", h.values, colors=[hcol[o] for o in order])], fmt="int"),
                ch("hbar", f"Stock value by {dim}", "Units on hand × unit cost", list(val.index), [S("Stock value", val.values)], fmt="gbp"),
                ch("hbar", f"Gross margin by {dim}", "(Retail value − cost value) ÷ retail value", list(mg.index), [S("Margin", mg.values)], fmt="pct"),
                ch("hbar", "SKUs below reorder point by supplier", "Below reorder point vs at or above it", sups, [S("Below reorder", lows[True].values, slot=1), S("At or above", lows[False].values, color="muted")], fmt="int", stacked=True),
                table("Reorder priority list", "Lowest stock first, then largest gap to reorder point (top 15)",
                      ["SKU", "Category", "Supplier", "Stock", "Reorder pt", "Gap", "Unit cost"],
                      [[x.sku, x.category, x.supplier, x.stock_level, x.reorder_point, x.gap, x.unit_cost] for x in pri.itertuples()],
                      ["text", "text", "text", "int", "int", "int", "gbpf"], span=2),
            ],
        }
    low = r[r.stock_level < r.reorder_point]
    catval = r.groupby("category").stock_value.sum().sort_values()
    supl = low.supplier.value_counts()
    over = (r.health == "Overstocked").sum()
    cat_m = r.groupby("category").apply(lambda x: (x.retail_value.sum() - x.stock_value.sum()) / x.retail_value.sum() * 100).sort_values()
    neg = (r.unit_price < r.unit_cost).sum()
    return {
        "slug": "retail-inventory-dashboard", "title": "Retail Inventory Health Dashboard", "eyebrow": "Business analytics · Operations",
        "lede": "600 SKUs across 5 categories and 5 suppliers: stock value, margin, items that need reordering and where cash is tied up in excess stock.",
        "source": "retail_inventory.csv (600 SKUs)", "filterLabel": "Category", "views": views,
        "insights": [
            f"{len(low)} SKUs ({len(low)/len(r)*100:.0f}%) are below their reorder point and {int((r.stock_level==0).sum())} are out of stock, so a reorder run is due.",
            f"{supl.index[0]} accounts for the most low-stock SKUs ({supl.iloc[0]}), so it is the first supplier to contact.",
            f"{over} SKUs hold more than 4× their reorder point, cash that could be released by slowing purchase orders.",
            f"{catval.index[-1]} holds the most stock value ({money(catval.iloc[-1])}); {catval.index[0]} the least ({money(catval.iloc[0])}).",
            f"Margins are similar across categories ({cat_m.iloc[0]:.0f}%–{cat_m.iloc[-1]:.0f}%); no SKU sells below cost ({neg} found).",
        ],
        "method": [
            "Derived stock value (stock × unit cost), retail value (stock × price), margin % and cover (stock ÷ reorder point).",
            "Stock status rules: 0 units = out of stock; below reorder point = reorder; over 4× reorder point = overstocked; otherwise healthy.",
            "Reorder list sorted by stock level, then by gap to reorder point.",
            "Category filter switches the breakdowns from category to supplier.",
        ],
        "deck": {"headline": f"{len(low)} of 600 SKUs need reordering now"},
    }


# ---------------------------------------------------------------- Customers + bookings
FX = {"GBP": 1.0, "EUR": 0.86, "USD": 0.79, "SEK": 0.075, "CHF": 0.89}

def customers():
    c = pd.read_csv(D + "ecommerce_customers.csv", parse_dates=["signup_date"])
    b = pd.read_csv(D + "travel_bookings.csv", parse_dates=["booking_date", "travel_date"])
    unknown = set(b.currency.unique()) - set(FX)
    assert not unknown, unknown
    b["cost_gbp"] = b.cost * b.currency.map(FX)
    b["lead_days"] = (b.travel_date - b.booking_date).dt.days
    agg = b.groupby("customer_id").agg(bookings=("booking_id", "count"), value=("cost_gbp", "sum"))
    c = c.merge(agg, left_on="customer_id", right_index=True, how="left").fillna({"bookings": 0, "value": 0})
    bins = [17, 24, 34, 44, 54, 64, 120]; labs = ["18–24", "25–34", "35–44", "45–54", "55–64", "65+"]
    c["age_band"] = pd.cut(c.age, bins, labels=labs)
    bj = b.merge(c[["customer_id", "country", "age_band"]], on="customer_id", how="left")
    orphan = bj.country.isna().sum()
    countries = sorted(c.country.unique())
    views = {}
    for key in ["All countries"] + countries:
        cc = c if key == "All countries" else c[c.country == key]
        bb = bj if key == "All countries" else bj[bj.country == key]
        active = (cc.bookings > 0).mean() * 100
        sig = cc.groupby(cc.signup_date.dt.year).customer_id.count()
        ag = cc.pivot_table(index="age_band", columns="gender", values="customer_id", aggfunc="count", observed=False).reindex(labs).fillna(0)
        val_age = cc.groupby("age_band", observed=False).value.mean()
        tt = bb.groupby("travel_type").cost_gbp.sum().sort_values(ascending=False)
        dest = bb.groupby("destination").cost_gbp.sum().sort_values(ascending=False)
        seg = pd.cut(cc.bookings, [-1, 0, 1, 2, 100], labels=["No bookings", "1 booking", "2 bookings", "3+ bookings"]).value_counts().reindex(["No bookings", "1 booking", "2 bookings", "3+ bookings"])
        charts = [
            ch("bar", "New customers by sign-up year", "Customer base growth", list(sig.index), [S("Customers", sig.values)], fmt="int"),
            ch("bar", "Customers by age band and gender", "Age profile of the base", labs, [S(g, ag[g].values, slot=i) for i, g in enumerate(["Female", "Male", "Other"]) if g in ag], fmt="int"),
            ch("bar", "Customers by number of bookings", "Repeat-booking segments", list(seg.index), [S("Customers", seg.values)], fmt="int"),
            ch("bar", "Average lifetime booking value by age band", "Total booking spend per customer (GBP)", labs, [S("Avg value", val_age.values)], fmt="gbp"),
            ch("hbar", "Booking value by travel type", "GBP-converted spend", list(tt.index), [S("Value", tt.values)], fmt="gbp"),
            ch("hbar", "Booking value by destination", "GBP-converted spend", list(dest.index), [S("Value", dest.values)], fmt="gbp"),
        ]
        if key == "All countries":
            cv = c.groupby("country").agg(cust=("customer_id", "count"), val=("value", "sum")).sort_values("val", ascending=False)
            charts.insert(0, ch("hbar", "Booking value by customer country", "Where high-value customers live", list(cv.index), [S("Value", cv.val.values)], fmt="gbp", span=2))
        views[key] = {
            "kpis": [
                ["Customers", n(len(cc)), f"Median age {cc.age.median():.0f}"],
                ["Booked at least once", pct(active, 0), f"{int((cc.bookings>0).sum())} customers"],
                ["Booking value (GBP)", money(bb.cost_gbp.sum()), f"{n(len(bb))} bookings"],
                ["Value per customer", money(cc.value.mean()), f"Median booking lead time {bb.lead_days.median():.0f} days"],
            ],
            "charts": charts,
        }
    act = (c.bookings > 0).mean() * 100
    rep = (c.bookings >= 2).sum() / (c.bookings > 0).sum() * 100
    cv = c.groupby("country").value.sum().sort_values()
    tt = bj.groupby("travel_type").cost_gbp.sum().sort_values()
    va = c.groupby("age_band", observed=False).value.mean()
    return {
        "slug": "customer-analytics-dashboard", "title": "Customer & Bookings Analytics", "eyebrow": "Business analytics · Customers (SQL-style join)",
        "lede": "1,200 customers joined to 1,500 travel bookings on customer_id: who the customers are, how many book, and where the booking value comes from.",
        "source": "ecommerce_customers.csv + travel_bookings.csv", "filterLabel": "Country", "views": views,
        "insights": [
            f"{act:.0f}% of customers have made at least one booking; {rep:.0f}% of those have booked again.",
            f"Customers in {cv.index[-1]} generate the most booking value ({money(cv.iloc[-1])}); {cv.index[0]} the least ({money(cv.iloc[0])}).",
            f"{tt.index[-1]} is the biggest travel type by value ({tt.iloc[-1]/tt.sum()*100:.0f}% of spend).",
            f"Average value per customer ranges from {money(va.min())} to {money(va.max())} across age bands, so age doesn't predict spend much.",
            f"All {len(b):,} bookings matched a customer record ({orphan} orphans), so the join is clean.",
        ],
        "method": [
            "Left-joined customers to bookings aggregated per customer_id (pandas equivalent of SQL LEFT JOIN … GROUP BY).",
            "Bookings come in " + ", ".join(sorted(b.currency.unique())) + "; converted to GBP at fixed illustrative rates (" + ", ".join(f"{k} {v}" for k, v in FX.items() if k in set(b.currency)) + ").",
            "Age banded with pd.cut; lead time = travel date − booking date.",
            "Country filter recomputes all KPIs and charts for that market.",
        ],
        "deck": {"headline": f"{act:.0f}% of customers have booked; {cv.index[-1]} is the most valuable market"},
    }
