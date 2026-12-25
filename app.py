import altair as alt, pandas as pd, streamlit as st
from core import load, orders, answers, quality, experiment

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_resource(show_spinner="Cleaning 340k rows (about a minute, first run only)")
def data():
    db = load(); d = orders(db)
    return d, answers(db), quality(db), experiment(db, d)

d, qa, (issues, counts), (exp, weekly, size, balance) = data()
st.title("Do Zippto’s late-night orders make money?")
tabs = st.tabs(["Dashboard", "12 questions", "Data quality", "Experiment", "Forecast", "CFO memo"])

with st.sidebar:
    st.header("Filters")
    f = d
    for col, label in [("city", "City"), ("band", "Hour band"), ("week", "Week"), ("grp", "Experiment group")]:
        pick = st.multiselect(label, sorted(d[col].dropna().unique()))
        if pick: f = f[f[col].isin(pick)]

def kpis(g):
    a = g.groupby(by, observed=True).agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                          margin_per_order=("cm", "mean"), on_time=("ontime", "mean"))
    rep = g.groupby([by, "customer_id"], observed=True).size().ge(2).groupby(level=0, observed=True).mean()
    a["repeat_rate"] = rep * 100; a["on_time"] *= 100
    return a.reset_index()

with tabs[0]:
    if f.empty:
        st.info("No orders match these filters. Remove one to continue.")
    else:
        for col, (k, v) in zip(st.columns(6), [("Orders", f"{len(f):,}"), ("GMV", f"₹{f.gmv.sum()/1e7:.2f} cr"),
            ("AOV", f"₹{f.gmv.mean():.0f}"), ("Margin / order", f"₹{f.cm.mean():.2f}"),
            ("Repeat rate", f"{f.customer_id.value_counts().ge(2).mean():.1%}"), ("On time", f"{f.ontime.mean():.1%}")]):
            col.metric(k, v)
        by = st.radio("Break down by", ["week", "city", "band", "grp"], horizontal=True)
        t = kpis(f)
        metric = st.selectbox("Chart", list(t.columns[1:]), index=3)
        st.altair_chart(alt.Chart(t.astype({by: str})).mark_bar().encode(x=alt.X(by, sort=None), y=metric, tooltip=list(t.columns)), use_container_width=True)
        st.dataframe(t.round(2), hide_index=True, use_container_width=True)
        st.subheader("Drill down")
        a, b = st.columns(2)
        city = a.selectbox("City", sorted(f.city.unique()))
        store = b.selectbox("Store", sorted(f[f.city == city].store_id.unique()))
        s = f[f.store_id == store]
        st.write(f"{len(s):,} orders, ₹{s.cm.mean():.2f} margin per order")
        st.dataframe(s.sort_values("ist", ascending=False).head(500)[["order_id", "ist", "gmv", "discount", "delivery_fee", "cm", "ontime"]], hide_index=True)
    st.caption("Margin includes night store cost, spread over each city-week’s night orders. Refunds are not deducted.")

with tabs[1]:
    for title, q, a in qa:
        st.subheader(title); st.dataframe(a, hide_index=True); st.code(q, language="sql")

with tabs[2]:
    st.dataframe(issues, hide_index=True, use_container_width=True)
    st.write("Row counts, before and after:", counts)

with tabs[3]:
    st.write("Users per group:", size.to_dict())
    st.write("City mix by group (randomisation check)"); st.dataframe(balance.round(3))
    st.write("Free delivery against control, with 95% intervals"); st.dataframe(exp.round(4), hide_index=True)
    st.write("Lift in night orders per user by week (%)")
    base = alt.Chart(weekly).encode(x="week:O")
    st.altair_chart(base.mark_errorbar().encode(y=alt.Y("low", title="lift %"), y2="high") + base.mark_line(point=True).encode(y="lift_pct"), use_container_width=True)

with tabs[4]:
    n = d[(d.night == 1) & (d.since == 1)].set_index("ist").resample("D").size()
    base = n.tail(28).groupby(n.tail(28).index.dayofweek).mean()
    days = pd.date_range(n.index[-1] + pd.Timedelta(days=1), periods=28)
    fc = pd.Series(base.loc[days.dayofweek].values, index=days)
    st.line_chart(pd.DataFrame({"actual": n, "forecast": fc}))
    st.caption("Weekday average of the last 4 weeks. It assumes no change in fees, stores or demand trend.")

with tabs[5]:
    st.markdown(open("MEMO.md", encoding="utf-8").read())
