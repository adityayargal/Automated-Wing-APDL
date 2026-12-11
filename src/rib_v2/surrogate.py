"""Gaussian-process surrogate on dimensionless ratios (one model per support case, hole family and output).

Trained on a single rib size; predicts other chords, thicknesses, stiffnesses and loads through the scaling laws.
    uv run python -m rib_v2.surrogate      -> data/v2_surrogate/surrogate_metrics.json
"""
import json
import warnings
from dataclasses import dataclass

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from sklearn.model_selection import KFold, cross_val_predict

from apdl_pipeline.paths import OUT_ROOT, REPO_ROOT
from rib_v2.dataset import BOUNDS, SUPPORTS, read

warnings.filterwarnings("ignore", category=ConvergenceWarning)
OUTPUTS = ("Lam", "Sig", "Del")
KEYS = {"holes": ("th", "rd", "phi", "fwh", "n"), "solid": ("th", "phi", "fwh")}
SCALE = {**BOUNDS, "n": (1, 3)}


def features(rows, family) -> np.ndarray:
    return np.array([[(r[k] - SCALE[k][0]) / (SCALE[k][1] - SCALE[k][0]) for k in KEYS[family]] for r in rows])


def new_gp(d: int) -> GaussianProcessRegressor:
    kern = ConstantKernel(4.0, (1e-2, 1e4)) * Matern([1.0] * d, (0.05, 200), nu=2.5) + WhiteKernel(1e-5, (1e-9, 1e-1))
    return GaussianProcessRegressor(kern, normalize_y=True, n_restarts_optimizer=3, random_state=0)


@dataclass
class Surrogate:
    models: dict      # (support, family, output) -> fitted GP on log(output)

    def predict(self, rows, support, output="Lam", k_sigma=0.0) -> np.ndarray:
        """Dimensionless output; k_sigma shifts by that many standard deviations (negative = conservative for Lam)."""
        out = np.empty(len(rows))
        for fam in ("holes", "solid"):
            idx = [i for i, r in enumerate(rows) if (r["n"] > 0) == (fam == "holes")]
            if not idx:
                continue
            if output == "Sig" and fam == "solid":
                out[idx] = 0.0
                continue
            m, s = self.models[support, fam, output].predict(features([rows[i] for i in idx], fam), return_std=True)
            out[idx] = np.exp(m + k_sigma * s)
        return out


def in_range(r, tol=1e-9) -> bool:
    keys = [k for k in BOUNDS if not (k == "rd" and r["n"] == 0)]
    return all(BOUNDS[k][0] - tol <= r[k] <= BOUNDS[k][1] + tol for k in keys)


def metrics(y, p) -> dict:
    e = np.abs(p / y - 1) * 100
    ly, lp = np.log(y), np.log(p)
    return dict(n=len(y), mape_pct=round(float(e.mean()), 2), median_pct=round(float(np.median(e)), 2),
                p95_pct=round(float(np.percentile(e, 95)), 2), max_pct=round(float(e.max()), 2),
                r2_log=round(float(1 - ((ly - lp) ** 2).sum() / ((ly - ly.mean()) ** 2).sum()), 5))


def raw_features(rows) -> np.ndarray:
    return np.array([[r["t"], r["rd"] * r["h"], (1 - r["phi"]) * r["P"] / 1e3, r["phi"] * r["P"] / 1e3, r["fwh"] * r["h"],
                      r["n"], r["h"], r["E"] / 1e5] for r in rows])


def main():
    rows = [r for r in read() if r["ok"]]
    models, rep = {}, {}
    for s in SUPPORTS:
        for fam in KEYS:
            tr = [r for r in rows if r["group"] == "train" and r["support"] == s and (r["n"] > 0) == (fam == "holes")]
            te = [r for r in rows if r["group"] == "test" and r["support"] == s and (r["n"] > 0) == (fam == "holes")]
            X, Xt = features(tr, fam), features(te, fam)
            for out in OUTPUTS:
                if out == "Sig" and fam == "solid":
                    continue
                y, yt = np.array([r[out] for r in tr]), np.array([r[out] for r in te])
                cv = cross_val_predict(new_gp(X.shape[1]), X, np.log(y), cv=KFold(5, shuffle=True, random_state=0))
                gp = new_gp(X.shape[1]).fit(X, np.log(y))
                m, sd = gp.predict(Xt, return_std=True)
                gb = GradientBoostingRegressor(n_estimators=600, max_depth=3, learning_rate=0.05, random_state=0)
                d = dict(cv5_same_rib=metrics(y, np.exp(cv)), test_unseen_ribs=metrics(yt, np.exp(m)),
                         test_gradient_boosting=metrics(yt, np.exp(gb.fit(X, np.log(y)).predict(Xt))),
                         test_inside_95_band=int((np.abs(np.log(yt) - m) < 1.96 * sd).sum()))
                models[s, fam, out] = gp
                rep[f"{s}/{fam}/{out}"] = d
                print(f"{s:9s} {fam:5s} {out}: CV {d['cv5_same_rib']['mape_pct']:5.2f}% | unseen ribs mean "
                      f"{d['test_unseen_ribs']['mape_pct']:5.2f}% max {d['test_unseen_ribs']['max_pct']:5.2f}% R2 "
                      f"{d['test_unseen_ribs']['r2_log']:.4f} | GB {d['test_gradient_boosting']['mape_pct']:5.2f}% | "
                      f"95% band {d['test_inside_95_band']}/{len(te)}", flush=True)
        # what happens without ratios: same GP, raw mm / N / MPa inputs, predicting lambda1 directly
        tr = [r for r in rows if r["group"] == "train" and r["support"] == s and r["n"] > 0]
        te = [r for r in rows if r["group"] == "test" and r["support"] == s and r["n"] > 0]
        A, At = raw_features(tr), raw_features(te)
        mu, sc = A.mean(0), np.where(A.std(0) > 1e-9, A.std(0), np.abs(A.mean(0)) + 1e-9)
        g = new_gp(A.shape[1]).fit((A - mu) / sc, np.log([r["lam1"] for r in tr]))
        rep[f"{s}/holes/lambda1_raw_inputs"] = dict(
            test_unseen_ribs=metrics(np.array([r["lam1"] for r in te]), np.exp(g.predict((At - mu) / sc))))
        print(f"{s:9s} raw mm/N inputs, unseen ribs:", rep[f"{s}/holes/lambda1_raw_inputs"]["test_unseen_ribs"], flush=True)
    (REPO_ROOT / "data" / "v2_surrogate" / "surrogate_metrics.json").write_text(json.dumps(rep, indent=1) + "\n")
    OUT_ROOT.mkdir(exist_ok=True)
    joblib.dump(Surrogate(models), OUT_ROOT / "surrogate.joblib")
    return Surrogate(models)


def load_or_train() -> Surrogate:
    p = OUT_ROOT / "surrogate.joblib"
    if not p.exists():
        from rib_v2 import surrogate as mod   # train through the importable module so the pickle resolves
        return mod.main()
    return joblib.load(p)


if __name__ == "__main__":
    from rib_v2 import surrogate as mod
    mod.main()
