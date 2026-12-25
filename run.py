from core import *
db = load(); d = orders(db)
for t, q, a in answers(db): print(t); print(a.to_string(index=False))
print(quality(db))
for x in experiment(db, d): print(x.to_string())
p = d[d.since == 1]
print(p.groupby(["city", "night"]).cm.mean(), p.groupby("band").cm.mean(), p.groupby("night")[["var_cm","gmv","delivery_fee","discount"]].mean())
n = p[p.night == 1]
print("night total", n.cm.sum(), "refund-adj", (n.cm.sum()-n.refund.sum())/len(n), "day refund-adj", (p[p.night==0].cm-p[p.night==0].refund).mean())
print(n.groupby("week").agg(orders=("cm","size"), cm=("cm","mean")), n.groupby(["grp","night"]).var_cm.mean(), d.ist.max(), p.groupby(["grp","night"]).delivery_fee.mean())
