"""Made-up firm and plant files shaped as the paper describes them, with a known industry-level truth.

python3 test/make_fake.py <folder> [seed]
Writes <folder>/firms.csv, <folder>/plants.csv (the inputs) and <folder>/truth.csv (industry x end-year totals, for the
tests only). Sizes from the paper: 16,227 firms, 19,448 plants, 245 industries in 24 divisions, years 1994 to 2015.
The elasticity used here (BETA) is ours and says nothing about the paper's estimate.
"""
import os
import sys

import numpy as np
import pandas as pd

BETA, GAMMA = 0.30, 0.15
YEARS = list(range(1994, 2016))
ENDS = [1995, 2000, 2005, 2010, 2015]
N_FIRMS, N_PLANTS, N_IND = 16227, 19448, 245


def main():
    out = sys.argv[1]
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1121
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)

    # industries: NAF rev. 2 style codes "DDxyZ" in divisions 10 to 33
    divs = np.arange(10, 34)
    per = np.full(24, 3) + rng.multinomial(N_IND - 72, np.ones(24) / 24)
    codes, cdiv = [], []
    for d, k in zip(divs, per):
        sub = rng.choice(np.arange(10, 100), size=k, replace=False)
        for x in sorted(sub):
            codes.append(f"{d:02d}{x:02d}Z")
            cdiv.append(d)
    codes, cdiv = np.array(codes), np.array(cdiv)
    J = len(codes)

    # industry truth, all years: logs of machines (M), other capital (O), employment (L)
    T = len(YEARS)
    stepM = rng.normal(0.02, 0.08, (J, T))
    stepO = 0.6 * stepM + rng.normal(0.0, 0.05, (J, T))  # other capital moves with machines (correlated supply shocks)
    logM = np.log(9e6) + rng.normal(0, 1.0, J)[:, None] + np.cumsum(stepM, axis=1)
    logO = np.log(6e6) + rng.normal(0, 1.0, J)[:, None] + np.cumsum(stepO, axis=1)
    logL = np.zeros((J, T))
    logL[:, YEARS.index(1995)] = np.log(4000) + rng.normal(0, 1.0, J)
    fe = {(d, e): rng.normal(-0.05, 0.08) for d in divs for e in ENDS[1:]}
    for a, b in zip(ENDS[:-1], ENDS[1:]):
        ia, ib = YEARS.index(a), YEARS.index(b)
        dM, dO = logM[:, ib] - logM[:, ia], logO[:, ib] - logO[:, ia]
        e = rng.normal(0, 0.10, J)
        logL[:, ib] = logL[:, ia] + BETA * dM + GAMMA * dO + np.array([fe[(d, b)] for d in cdiv]) + e
    # years between end points: straight line in logs, plus noise
    for y in YEARS:
        if y in ENDS:
            continue
        if y < 1995:
            logL[:, YEARS.index(y)] = logL[:, YEARS.index(1995)] + rng.normal(0, 0.02, J)
            continue
        a = max(e for e in ENDS if e < y)
        b = min(e for e in ENDS if e > y)
        w = (y - a) / (b - a)
        logL[:, YEARS.index(y)] = (1 - w) * logL[:, YEARS.index(a)] + w * logL[:, YEARS.index(b)] + rng.normal(0, 0.02, J)
    M, O, L = np.exp(logM), np.exp(logO), np.exp(logL)

    # 8 industry-end-year machine totals left blank: 4 at 1995, 4 at 2015, in different industries
    bl = rng.choice(J, size=8, replace=False)
    blank = {(bl[i], 1995) for i in range(4)} | {(bl[i], 2015) for i in range(4, 8)}

    # firms: one anchor firm per industry present every year, the rest with entry, exit and a few code changes
    sirens = rng.choice(np.arange(100_000_000, 999_999_999), size=N_FIRMS + 800, replace=False).astype(str)
    size = np.exp(rng.normal(0, 1.2, N_FIRMS))
    ind0 = np.concatenate([np.arange(J), rng.integers(0, J, N_FIRMS - J)])
    entry = np.where(rng.random(N_FIRMS) < 0.6, 1994, rng.integers(1995, 2013, N_FIRMS))
    exit_ = np.where(rng.random(N_FIRMS) < 0.25, rng.integers(1998, 2015, N_FIRMS), 2015)
    exit_ = np.maximum(exit_, entry + 1)
    entry[:J], exit_[:J] = 1994, 2015
    switch_year = np.where(rng.random(N_FIRMS) < 0.03, rng.integers(1996, 2015, N_FIRMS), 9999)
    switch_year[:J] = 9999
    ind1 = ind0.copy()
    for i in np.where(switch_year < 9999)[0]:
        same = np.where(cdiv == cdiv[ind0[i]])[0]
        ind1[i] = rng.choice(same)
    landfrac0 = np.where(rng.random(N_FIRMS) < 0.4, 0.0, rng.uniform(0.01, 0.06, N_FIRMS))
    bfrac = rng.uniform(0.4, 0.7, N_FIRMS)

    rows = []
    firm_emp = {}
    for t, y in enumerate(YEARS):
        active = np.where((entry <= y) & (exit_ >= y))[0]
        ind = np.where(y >= switch_year[active], ind1[active], ind0[active])
        for j in np.unique(ind):
            f = active[ind == j]
            wM = size[f] * np.exp(rng.normal(0, 0.1, len(f)))
            wO = size[f] * np.exp(rng.normal(0, 0.1, len(f)))
            wL = size[f] * np.exp(rng.normal(0, 0.1, len(f)))
            km = M[j, t] * wM / wM.sum()
            ko = O[j, t] * wO / wO.sum()
            em = L[j, t] * wL / wL.sum()
            if (j, y) in blank:
                km = np.full(len(f), np.nan)
            land = ko * landfrac0[f]
            build = (ko - land) * bfrac[f]
            other = ko - land - build
            land = np.where(land == 0, np.nan, land)  # no land owned: blank cell, as in tax returns
            for k, i in enumerate(f):
                rows.append((sirens[i], y, codes[j], km[k], land[k], build[k], other[k], 2.5 * em[k] * 1e3))
                firm_emp[(i, y)] = em[k]
    firms = pd.DataFrame(rows, columns=["siren", "year", "naf", "k_machines", "k_land", "k_buildings", "k_other", "sales"])

    # 800 firms outside manufacturing (wholesale trade), present every year
    nm = []
    for i in range(800):
        for y in YEARS:
            nm.append((sirens[N_FIRMS + i], y, "4669B", *np.exp(rng.normal(13, 1, 4)), 1e6))
    firms = pd.concat([firms, pd.DataFrame(nm, columns=firms.columns)], ignore_index=True)
    firms = firms.sort_values(["siren", "year"]).reset_index(drop=True)

    # plants: one per firm, the extra plants spread over firms; fixed shares of firm employment
    extra = rng.integers(0, N_FIRMS, N_PLANTS - N_FIRMS)
    owner = np.concatenate([np.arange(N_FIRMS), extra])
    nic = {}
    pshare = rng.uniform(0.2, 1.0, N_PLANTS)
    tot = pd.Series(pshare).groupby(owner).sum()
    pshare = pshare / tot.reindex(owner).values
    hpw = np.exp(rng.normal(np.log(1550), 0.08, N_FIRMS))
    prow = []
    for p, i in enumerate(owner):
        nic[p] = f"{sirens[i]}{rng.integers(10, 99999):05d}"
        for y in range(entry[i], exit_[i] + 1):
            e = firm_emp[(i, y)] * pshare[p]
            prow.append((nic[p], sirens[i], y, e, e * hpw[i]))
    # plants of the non-manufacturing firms, and 50 orphan plants whose firm is not in the balance sheets
    for i in range(800):
        for y in YEARS:
            prow.append((f"{sirens[N_FIRMS + i]}00011", sirens[N_FIRMS + i], y, 50.0, 50.0 * 1600))
    for k in range(50):
        s = str(rng.integers(100_000_000, 999_999_999))
        while s in set(sirens):
            s = str(rng.integers(100_000_000, 999_999_999))
        for y in YEARS:
            prow.append((f"{s}00012", s, y, 80.0, 80.0 * 1600))
    plants = pd.DataFrame(prow, columns=["siret", "siren", "year", "employment", "hours"])
    plants = plants.sort_values(["siret", "year"]).reset_index(drop=True)

    tr = []
    for j in range(J):
        for y in ENDS:
            t = YEARS.index(y)
            tr.append((codes[j], int(cdiv[j]), y, L[j, t], np.nan if (j, y) in blank else M[j, t], O[j, t]))
    truth = pd.DataFrame(tr, columns=["industry", "division", "year", "employment", "machines", "other_capital"])

    firms.to_csv(os.path.join(out, "firms.csv"), index=False)
    plants.to_csv(os.path.join(out, "plants.csv"), index=False)
    truth.to_csv(os.path.join(out, "truth.csv"), index=False)
    print(f"firms rows {len(firms)}, plants rows {len(plants)}, industries {J}, manufacturing firms {N_FIRMS}, plants {N_PLANTS}")


if __name__ == "__main__":
    main()
