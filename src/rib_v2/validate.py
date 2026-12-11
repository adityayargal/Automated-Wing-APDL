"""Surrogate validation beyond a single error figure. Needs only the committed dataset, not ANSYS.

1. Model comparison: Gaussian process, tuned gradient boosting, quadratic response surface (same data, same test ribs)
2. Learning curve: how many ANSYS runs are really needed
3. Safety margin: how often the 2-sigma lower estimate is still above the ANSYS value
4. Stress tests where the model should struggle: unseen hole count, unseen load mix
    uv run rib-validate      -> data/v2_surrogate/validation.json
"""
import json

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, KFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

from apdl_pipeline.paths import REPO_ROOT
from rib_v2.dataset import SUPPORTS, read
from rib_v2.surrogate import features, metrics, new_gp

OUT = REPO_ROOT / "data" / "v2_surrogate" / "validation.json"
CV = KFold(5, shuffle=True, random_state=0)


def tuned_gb(X, y):
    """Gradient boosting with settings chosen by cross-validation on the training ribs only."""
    grid = {"n_estimators": [400, 1200], "max_depth": [2, 3, 4], "learning_rate": [0.03, 0.1], "subsample": [0.6, 1.0]}
    return GridSearchCV(GradientBoostingRegressor(random_state=0), grid, cv=CV, n_jobs=4).fit(X, y)


def quadratic():
    return make_pipeline(PolynomialFeatures(2), Ridge(1e-4))


def xy(rows):
    return features(rows, "holes"), np.log([r["Lam"] for r in rows])


def main():
    rows = [r for r in read() if r["ok"] and r["n"] > 0]
    rep = {}
    for s in SUPPORTS:
        tr = [r for r in rows if r["support"] == s and r["group"] == "train"]
        te = [r for r in rows if r["support"] == s and r["group"] == "test"]
        (X, y), (Xt, yt) = xy(tr), xy(te)
        d = rep[s] = {}

        gs = tuned_gb(X, y)
        models = {"gaussian_process": new_gp(X.shape[1]), "gradient_boosting_tuned": gs.best_estimator_,
                  "quadratic_fit": quadratic()}
        d["gradient_boosting_settings"] = gs.best_params_
        d["models"] = {}
        for name, m in models.items():
            cv = cross_val_predict(m, X, y, cv=CV)
            d["models"][name] = dict(cv5=metrics(np.exp(y), np.exp(cv)),
                                     unseen_ribs=metrics(np.exp(yt), np.exp(m.fit(X, y).predict(Xt))))
            a, b = d["models"][name]["cv5"], d["models"][name]["unseen_ribs"]
            print(f"{s:8s} {name:24s} CV mean {a['mape_pct']:5.2f}% | unseen ribs mean {b['mape_pct']:5.2f}% worst {b['max_pct']:5.2f}%", flush=True)

        d["learning_curve"] = []
        rng = np.random.default_rng(0)
        for n in (30, 60, 120, 180, 240):
            reps = [rng.permutation(len(tr))[:n] for _ in range(1 if n == len(tr) else 5)]
            gp = [metrics(np.exp(yt), np.exp(new_gp(X.shape[1]).fit(X[i], y[i]).predict(Xt)))["mape_pct"] for i in reps]
            gb = [metrics(np.exp(yt), np.exp(GradientBoostingRegressor(random_state=0, **gs.best_params_).fit(X[i], y[i]).predict(Xt)))["mape_pct"]
                  for i in reps]
            d["learning_curve"].append(dict(runs=n, gp_mean_err_pct=round(float(np.mean(gp)), 2), gb_mean_err_pct=round(float(np.mean(gb)), 2)))
            print(f"{s:8s} trained on {n:3d} runs: GP {np.mean(gp):5.2f}%  GB {np.mean(gb):5.2f}%", flush=True)

        # out-of-fold mean and sigma for every training rib, plus the unseen ribs
        mu, sd = np.empty(len(y)), np.empty(len(y))
        for a, b in CV.split(X):
            mu[b], sd[b] = new_gp(X.shape[1]).fit(X[a], y[a]).predict(X[b], return_std=True)
        mt, st = models["gaussian_process"].predict(Xt, return_std=True)
        M, S, Y = np.r_[mu, mt], np.r_[sd, st], np.r_[y, yt]
        over = np.exp(M - 2 * S - Y) - 1
        d["safety"] = dict(cases=len(Y), inside_95_band_pct=round(float(100 * np.mean(np.abs(Y - M) < 1.96 * S)), 1),
                           two_sigma_estimate_unsafe_cases=int((over > 0).sum()), worst_unsafe_overestimate_pct=round(float(100 * max(over.max(), 0)), 2))
        print(f"{s:8s} safety:", d["safety"], flush=True)

        d["stress_tests"] = {}
        al = tr + te
        splits = {"never saw 2-hole ribs": ([r for r in al if r["n"] != 2], [r for r in al if r["n"] == 2]),
                  "never saw load mix phi > 0.7": ([r for r in al if r["phi"] <= 0.7], [r for r in al if r["phi"] > 0.7]),
                  "never saw holes d/h > 0.5": ([r for r in al if r["rd"] <= 0.5], [r for r in al if r["rd"] > 0.5])}
        for name, (a, b) in splits.items():
            (Xa, ya), (Xb, yb) = xy(a), xy(b)
            g = metrics(np.exp(yb), np.exp(new_gp(X.shape[1]).fit(Xa, ya).predict(Xb)))
            t = metrics(np.exp(yb), np.exp(GradientBoostingRegressor(random_state=0, **gs.best_params_).fit(Xa, ya).predict(Xb)))
            d["stress_tests"][name] = dict(n=len(b), gp_mean_pct=g["mape_pct"], gp_worst_pct=g["max_pct"], gb_mean_pct=t["mape_pct"], gb_worst_pct=t["max_pct"])
            print(f"{s:8s} {name}: GP mean {g['mape_pct']:.2f}% worst {g['max_pct']:.2f}% | GB mean {t['mape_pct']:.2f}% worst {t['max_pct']:.2f}%", flush=True)
    OUT.write_text(json.dumps(rep, indent=1) + "\n")


if __name__ == "__main__":
    main()
