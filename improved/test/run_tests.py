"""Tests on made-up files. python3 test/run_tests.py [<made-up folder>] ; writes out/checks.txt.

1. The made-up files are made (or reused) by test/make_fake.py; the oracle regression runs on the generator's industry truth.
2. Our code, from the firm and plant files, must give the oracle's coefficient and standard error to 1e-8, and its N.
3. Planted errors must each break check 2.
"""
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
sys.path.insert(0, os.path.join(ROOT, "test"))
import aabj  # noqa: E402
from oracle import oracle  # noqa: E402

TOL = 1e-8
lines = []


def check(name, a, b, ok):
    lines.append(f"{'PASS' if ok else 'FAIL'}\t{name}\t{a}\t{b}")
    return ok


def main():
    fake = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "test", "madeup")
    if not os.path.exists(os.path.join(fake, "truth.csv")):
        subprocess.run([sys.executable, os.path.join(ROOT, "test", "make_fake.py"), fake], check=True)
    s = aabj.load_settings(os.path.join(ROOT, "code", "settings.json"))
    firms, plants = aabj.read_inputs(fake)
    truth = os.path.join(fake, "truth.csv")

    ob, ose, on = oracle(truth, control=True)
    r = aabj.estimate(firms, plants, s)
    check("column 2: coefficient, ours vs oracle", f"{r['coef']:.10f}", f"{ob:.10f}", abs(r["coef"] - ob) < TOL)
    check("column 2: s.e. (HC1), ours vs oracle", f"{r['se']:.10f}", f"{ose:.10f}", abs(r["se"] - ose) < TOL)
    check("column 2: N cells, ours vs oracle", r["n"], on, r["n"] == on)
    check("made-up N is 245 x 4 - 8 = 972 (by construction)", r["n"], 972, r["n"] == 972)
    check("coefficient near the made-up truth 0.30 (within 4 s.e.)", f"{r['coef']:.4f}", "0.30", abs(r["coef"] - 0.30) < 4 * r["se"])
    drops = " | ".join(r["log"])
    check("dropped rows are counted: 17600 non-manufacturing firm-years",
          r["log"][0], 17600, "dropped: 17600" in r["log"][0])
    check("dropped rows are counted: 18700 plant-years (17600 non-manufacturing + 1100 orphan)",
          r["log"][1], 18700, "dropped: 18700" in r["log"][1])
    s1 = dict(s, control=False)
    ob1, ose1, _ = oracle(truth, control=False)
    r1 = aabj.estimate(firms, plants, s1)
    check("column 1 (no control): coefficient, ours vs oracle", f"{r1['coef']:.10f}", f"{ob1:.10f}", abs(r1["coef"] - ob1) < TOL)

    # independent statsmodels-free recomputation from our own cells file: a second path for the regression step
    d = r["cells"]
    X = np.column_stack([d["dM"], d["dO"]] + [((d["division"] == g[0]) & (d["end"] == g[1])).astype(float)
                                               for g in sorted(set(zip(d["division"], d["end"])))])
    b2 = np.linalg.lstsq(X, d["dL"].values, rcond=None)[0][0]
    check("regression step, numpy on our cells vs statsmodels", f"{b2:.10f}", f"{r['coef']:.10f}", abs(b2 - r["coef"]) < TOL)

    # planted errors: each must break the exact comparison with the oracle
    planted = []

    def run_with(name, patch):
        saved = {k: getattr(aabj, k) for k in patch}
        try:
            for k, v in patch.items():
                setattr(aabj, k, v)
            rr = aabj.estimate(firms, plants, s)
            caught = abs(rr["coef"] - ob) >= TOL or rr["n"] != on
            planted.append((name, rr["coef"], rr["n"], caught))
        except Exception as e:  # an error that stops the run is also caught
            planted.append((name, float("nan"), 0, True))
            lines.append(f"note\tplanted '{name}' stopped the run: {type(e).__name__}")
        finally:
            for k, v in saved.items():
                setattr(aabj, k, v)

    orig_iy = aabj.industry_year
    orig_fy = aabj.five_year_changes

    def iy_wrong_key(f, plants_, s_, log):
        p2 = plants_.drop(columns=["siren"]).copy()
        last = f.sort_values("year").groupby("siren")["cell"].last()
        p2["siren"] = p2["siret"].str[:9]
        p2 = p2[p2["siren"].isin(last.index)]
        p2["year"] = p2["year"]
        f2 = f.copy()
        f2["cell"] = f2["siren"].map(last)
        # firm's last code used for every year (merge ignores the year)
        t = orig_iy(f, plants_, s_, log)
        m = p2.merge(last.rename("cell").reset_index(), on="siren", how="left")
        emp = m.groupby(["cell", "year"])[["employment", "hours"]].sum(min_count=1)
        t = t.drop(columns=["employment", "hours"]).set_index(["cell", "year"]).join(emp).reset_index()
        return t

    def iy_mean(f, plants_, s_, log):
        t = orig_iy(f, plants_, s_, log)
        caps = ["k_machines", "k_land", "k_buildings", "k_other"]
        mean = f.groupby(["cell", "year"])[caps].mean()
        return t.drop(columns=caps).set_index(["cell", "year"]).join(mean).reset_index()

    def iy_blank_as_zero(f, plants_, s_, log):
        t = orig_iy(f, plants_, s_, log)
        caps = ["k_machines", "k_land", "k_buildings", "k_other"]
        z = f.groupby(["cell", "year"])[caps].sum()  # no min_count: blank-only totals become 0
        z["k_machines"] = z["k_machines"].replace(0, 1.0)  # a zero would be dropped as log(0); keep it as a tiny value
        return t.drop(columns=caps).set_index(["cell", "year"]).join(z).reset_index()

    def fy_four_years(t, s_, log):
        return orig_fy(t, dict(s_, period_ends=[1995, 1999, 2003, 2007, 2011, 2015]), log)

    def fy_levels(t, s_, log):
        t2 = t.copy()
        for c in ["employment", "k_machines", "k_land", "k_buildings", "k_other"]:
            t2[c] = np.exp(t2[c] / t2[c].median())  # so that log() returns levels (scaled)
        return orig_fy(t2, s_, log)

    run_with("plants merged by siren only, firm's last code for every year", {"industry_year": iy_wrong_key})
    run_with("industry totals by mean instead of sum", {"industry_year": iy_mean})
    run_with("blank-only machine totals counted (sum without min_count)", {"industry_year": iy_blank_as_zero})
    run_with("four-year window", {"five_year_changes": fy_four_years})
    run_with("levels instead of logs", {"five_year_changes": fy_levels})
    rr = aabj.estimate(firms, plants, dict(s, control=False))
    planted.append(("control left out (column 1 compared with the column 2 oracle)", rr["coef"], rr["n"], abs(rr["coef"] - ob) >= TOL))
    for name, b, n, caught in planted:
        check(f"planted error caught: {name}", f"{b:.6f} (N {n})", f"{ob:.6f} (N {on})", caught)

    out = os.path.join(ROOT, "out")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "checks.txt"), "w") as f:
        f.write("result\tcheck\tours\tother\n")
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    nfail = sum(1 for l in lines if l.startswith("FAIL"))
    print(f"{nfail} failed")
    sys.exit(1 if nfail else 0)


if __name__ == "__main__":
    main()
