import io, json, re, sqlite3, zipfile
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).parent

def load():
    db = sqlite3.connect(":memory:", check_same_thread=False)
    z = zipfile.ZipFile(ROOT / "data/zippto.zip")
    for n in z.namelist():
        if n.endswith(".csv"):
            pd.read_csv(io.BytesIO(z.read(n))).to_sql(Path(n).stem, db, index=False)
    db.executescript((ROOT / "clean.sql").read_text())
    return db

def answers(db):
    parts = re.split(r"^-- (Q\d+.*)$", (ROOT / "questions.sql").read_text(), flags=re.M)[1:]
    return [(t, q.strip(), pd.read_sql(q, db)) for t, q in zip(parts[::2], parts[1::2])]

def orders(db):
    d = pd.read_sql("SELECT * FROM d", db, parse_dates=["ist"])
    # spread each city's weekly night store cost over that city-week's night orders
    fixed = dict(db.execute("SELECT city, cost/8 FROM fixed"))
    night = (d.night == 1) & (d.since == 1)
    n = d[night].groupby(["city", "week"]).order_id.transform("size")
    d["store_cost"] = 0.0
    d.loc[night, "store_cost"] = d.loc[night, "city"].map(fixed) / n
    d["cm"] = d.var_cm - d.store_cost
    d["band"] = pd.cut(d.hour, [-1, 3, 11, 16, 23], labels=["Night 00-04", "Morning 04-12", "Afternoon 12-17", "Evening 17-24"])
    return d

def quality(db):
    n = lambda q: db.execute(q).fetchone()[0]
    return pd.DataFrame([
        ("Duplicate order rows (exact, or same order in two formats)", n("SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup)"), "Keep one row per order_id"),
        ("City spelling variants", n("SELECT count(*) FROM orders WHERE city NOT IN ('Mumbai','Bengaluru','Gurugram','Hyderabad')"), "Map to 4 canonical cities"),
        ("UTC timestamps (legacy_pos)", n("SELECT count(*) FROM orders WHERE source_system='legacy_pos'"), "Add 5h30m to get IST"),
        ("Test orders", n("SELECT count(*) FROM orders WHERE is_test=1"), "Removed"),
        ("Refunds as negative rows", n("SELECT count(*) FROM orders WHERE status='REFUNDED'"), "Linked to the original order, not counted as orders"),
        ("Cancelled orders", n("SELECT count(*) FROM orders WHERE status='CANCELLED'"), "Excluded"),
    ], columns=["Issue", "Raw rows affected", "Fix"]), {
        "raw rows": n("SELECT count(*) FROM orders"), "after de-duplication": n("SELECT count(*) FROM dedup"),
        "after removing tests": n("SELECT count(*) FROM clean"), "delivered orders": n("SELECT count(*) FROM d")}

def users(db, d):
    u = pd.read_sql("SELECT e.customer_id, experiment_group grp, city, signup_date FROM experiment_assignment e LEFT JOIN customers USING(customer_id)", db).set_index("customer_id")
    post, night = d[d.since == 1], d[(d.since == 1) & (d.night == 1)]
    add = {"converted": night.groupby("customer_id").size().clip(upper=1), "night_orders": night.groupby("customer_id").size(),
           "day_orders": post[post.night == 0].groupby("customer_id").size(), "night_gmv": night.groupby("customer_id").gmv.sum(),
           "night_cm": night.groupby("customer_id").var_cm.sum(), "total_cm": post.groupby("customer_id").var_cm.sum(),
           "pre_orders": d[d.since == 0].groupby("customer_id").size()}
    for k, v in add.items():
        u[k] = v.reindex(u.index).fillna(0)
    return u

def compare(t, c):
    diff = t.mean() - c.mean(); se = np.sqrt(t.var()/len(t) + c.var()/len(c))
    from math import erfc, sqrt
    return dict(control=c.mean(), free=t.mean(), diff=diff, low=diff-1.96*se, high=diff+1.96*se,
                lift_pct=100*diff/c.mean(), p=erfc(abs(diff/se)/sqrt(2)))

def experiment(db, d):
    u = users(db, d); t, c = u[u.grp == "free_delivery"], u[u.grp == "control"]
    names = {"pre_orders": "Balance: pre-launch orders/user", "converted": "Conversion to night", "night_orders": "Night orders/user",
             "day_orders": "Day orders/user", "night_cm": "Night variable margin/user (Rs)", "total_cm": "All-day variable margin/user (Rs)"}
    rows = [dict(metric=v, **compare(t[k], c[k])) for k, v in names.items()]
    night = d[(d.since == 1) & (d.night == 1) & d.grp.notna()]
    # per-order metrics use user-level ratio (delta method) because orders cluster within users
    for k, col, label in [("night_gmv", "gmv", "Night AOV (Rs)"), ("night_cm", "var_cm", "Night variable margin/order (Rs)")]:
        r = [(g[k].sum()/g.night_orders.sum(), g) for g in (c, t)]
        se = np.sqrt(sum((g[k]-m*g.night_orders).var()/len(g)/g.night_orders.mean()**2 for m, g in r))
        diff = r[1][0]-r[0][0]
        from math import erfc, sqrt
        rows.append(dict(metric=label, control=r[0][0], free=r[1][0], diff=diff, low=diff-1.96*se, high=diff+1.96*se,
                         lift_pct=100*diff/abs(r[0][0]), p=erfc(abs(diff/se)/sqrt(2))))
    size = u.grp.value_counts()
    weekly = []
    for w, g in night.groupby("week"):
        k = g.groupby("customer_id").size().reindex(u.index).fillna(0)
        x = compare(k[t.index], k[c.index])
        weekly.append((w, x["lift_pct"], 100*x["low"]/x["control"], 100*x["high"]/x["control"]))
    return pd.DataFrame(rows), pd.DataFrame(weekly, columns=["week", "lift_pct", "low", "high"]), size, pd.crosstab(u.city, u.grp, normalize="columns")
