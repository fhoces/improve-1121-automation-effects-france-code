"""Independent regression on the generator's industry truth (written apart from code/aabj.py, numpy only)."""
import numpy as np
import pandas as pd

ENDS = [1995, 2000, 2005, 2010, 2015]


def oracle(truth_csv, control=True):
    t = pd.read_csv(truth_csv, dtype={"industry": str})
    w = {c: t.pivot(index="industry", columns="year", values=c) for c in ["employment", "machines", "other_capital"]}
    div = t.groupby("industry")["division"].first()
    ys, xs, ds, es = [], [], [], []
    for a, b in zip(ENDS[:-1], ENDS[1:]):
        dl = np.log(w["employment"][b]) - np.log(w["employment"][a])
        dm = np.log(w["machines"][b]) - np.log(w["machines"][a])
        do = np.log(w["other_capital"][b]) - np.log(w["other_capital"][a])
        for ind in dl.index:
            if np.isfinite(dl[ind]) and np.isfinite(dm[ind]) and np.isfinite(do[ind]):
                ys.append(dl[ind]); xs.append((dm[ind], do[ind])); ds.append(div[ind]); es.append(b)
    y = np.array(ys)
    x = np.array(xs) if control else np.array(xs)[:, :1]
    groups = sorted(set(zip(ds, es)))
    D = np.zeros((len(y), len(groups)))
    gi = {g: k for k, g in enumerate(groups)}
    for r, g in enumerate(zip(ds, es)):
        D[r, gi[g]] = 1.0
    X = np.hstack([x, D])
    n, k = X.shape
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    XtXi = np.linalg.pinv(X.T @ X)
    rank = np.linalg.matrix_rank(X)
    V = XtXi @ (X.T * u**2) @ X @ XtXi * n / (n - rank)
    return float(beta[0]), float(np.sqrt(V[0, 0])), n
