"""Industry-level elasticity of employment to machines (Table 7, column 2 of the OFCE working paper 01/2020).

Written from the paper's words only. Never run on the authors' data (French administrative files held in a secure data centre).
Steps: firm balance sheets + plant employment -> industry-year totals -> five-year log changes -> OLS with 2-digit industry x
end-year dummies and the change in other capital as control.
"""
import json
import os

import numpy as np
import pandas as pd

FIRM_COLS = ["siren", "year", "naf", "k_machines", "k_land", "k_buildings", "k_other", "sales"]
PLANT_COLS = ["siret", "siren", "year", "employment", "hours"]


def load_settings(path):
    with open(path) as f:
        raw = json.load(f)
    s = {k: v["value"] for k, v in raw.items() if not k.startswith("_")}
    for k, v in raw.items():
        if not k.startswith("_") and v["value"] not in v["options"]:
            raise SystemExit(f"setting {k}={v['value']} is not one of {v['options']}")
    return s


def read_inputs(folder):
    out = {}
    for name, cols in (("firms.csv", FIRM_COLS), ("plants.csv", PLANT_COLS)):
        p = os.path.join(folder, name)
        if not os.path.exists(p):
            raise SystemExit(f"STOP: input file missing: {name} in the inputs folder")
        df = pd.read_csv(p, dtype={"siren": str, "siret": str, "naf": str})
        miss = [c for c in cols if c not in df.columns]
        if miss:
            raise SystemExit(f"STOP: {name} lacks columns {miss}")
        out[name] = df
    return out["firms.csv"], out["plants.csv"]


def firm_industry(firms, s, log):
    """Keep manufacturing firm-years; set the industry cell and the 2-digit division."""
    f = firms.copy()
    if s["industry_assignment"] == "first":
        first = f.sort_values("year").groupby("siren")["naf"].first()
        f["cell"] = f["siren"].map(first)
    else:
        f["cell"] = f["naf"]
    div = pd.to_numeric(f["cell"].str[: s["division_digits"]], errors="coerce")
    lo, hi = s["manufacturing_divisions"]
    keep = div.between(lo, hi)
    log.append(f"firm-years read: {len(f)}; outside manufacturing divisions {lo}-{hi}, dropped: {int((~keep).sum())}")
    f = f[keep].copy()
    f["division"] = div[keep].astype(int)
    return f


def industry_year(f, plants, s, log):
    """Industry-year totals. A total made only of blanks stays blank (min_count=1)."""
    caps = ["k_machines", "k_land", "k_buildings", "k_other"]
    tot = f.groupby(["cell", "year"])[caps].sum(min_count=1)
    # plants: merged to their firm-year by siren and year
    m = plants.merge(f[["siren", "year", "cell"]], on=["siren", "year"], how="left", validate="many_to_one")
    orphan = m["cell"].isna()
    log.append(f"plant-years read: {len(plants)}; without a manufacturing firm-year in the balance sheets, dropped: {int(orphan.sum())}")
    m = m[~orphan]
    emp = m.groupby(["cell", "year"])[["employment", "hours"]].sum(min_count=1)
    t = tot.join(emp, how="outer").reset_index()
    t["division"] = pd.to_numeric(t["cell"].str[: s["division_digits"]]).astype(int)
    return t


def five_year_changes(t, s, log):
    ends = s["period_ends"]
    lab = s["employment_measure"]
    t = t[t["year"].isin(ends)].copy()
    t["k_othersum"] = t[["k_land", "k_buildings", "k_other"]].sum(axis=1, min_count=1)
    vars_ = {"L": lab, "M": "k_machines", "O": "k_othersum", "OL": "k_land", "OB": "k_buildings", "OO": "k_other"}
    for k, c in vars_.items():
        v = t[c].where(t[c] > 0)
        t["log" + k] = np.log(v)
    t = t.sort_values(["cell", "year"])
    rows = []
    for a, b in zip(ends[:-1], ends[1:]):
        A = t[t["year"] == a].set_index("cell")
        B = t[t["year"] == b].set_index("cell")
        j = B.join(A, lsuffix="", rsuffix="_0", how="outer")
        d = pd.DataFrame({"cell": j.index, "end": b})
        for k in vars_:
            d["d" + k] = (j["log" + k] - j["log" + k + "_0"]).values
        d["division"] = j["division"].fillna(j["division_0"]).values
        d["base_L"] = j[lab + "_0"].values
        rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    need = ["dL", "dM"] + (["dO"] if s["other_capital"] == "sum" else ["dOL", "dOB", "dOO"]) * bool(s["control"])
    ok = d[need].notna().all(axis=1)
    log.append(f"industry-period cells: {len(d)}; with a blank or zero total at either end, dropped: {int((~ok).sum())}; kept: {int(ok.sum())}")
    return d[ok].reset_index(drop=True), need


def ols(d, need, s):
    """OLS of dL on dM (+ control) and division x end-year dummies. Returns coef, se, n."""
    import statsmodels.api as sm
    xs = [c for c in need if c != "dL"]
    fe = pd.get_dummies(d["division"].astype(int).astype(str) + "_" + d["end"].astype(str), drop_first=False, dtype=float)
    X = pd.concat([d[xs].astype(float), fe], axis=1)
    y = d["dL"].astype(float)
    if s["weights"] == "base_employment":
        mod = sm.WLS(y, X, weights=d["base_L"].astype(float))
    else:
        mod = sm.OLS(y, X)
    if s["se"] == "cluster_industry":
        codes = pd.factorize(d["cell"])[0]
        res = mod.fit(cov_type="cluster", cov_kwds={"groups": codes})
    else:
        res = mod.fit(cov_type="HC1")
    return float(res.params["dM"]), float(res.bse["dM"]), int(res.nobs)


def estimate(firms, plants, s):
    log = []
    f = firm_industry(firms, s, log)
    t = industry_year(f, plants, s, log)
    d, need = five_year_changes(t, s, log)
    b, se, n = ols(d, need, s)
    return {"coef": b, "se": se, "n": n, "cells": d, "log": log}
