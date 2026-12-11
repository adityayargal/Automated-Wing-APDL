"""Checks that run without ANSYS: committed data integrity, geometry, load scaling, surrogate accuracy."""
import json
import math

import pytest

from apdl_pipeline.paths import REPO_ROOT
from rib_v2.dataset import SUPPORTS, design, read
from rib_v2.reference import Reference
from rib_v2.wing import WINGS, station

DATA = REPO_ROOT / "data" / "v2_surrogate"


def test_dataset_complete_and_consistent():
    rows = read()
    assert {r["name"] for r in rows if r["ok"]} == {j["name"] for j in design()}
    for r in rows:
        assert abs(r["mass_kg"] / r["mass_analytic_kg"] - 1) < 1e-3
        assert abs(r["f_applied"] + r["reaction"]) < 1e-6 * r["P"]
        assert math.isclose(r["Lam"], r["lam1"] * r["P"] * r["h"] / (r["E"] * r["t"] ** 3), rel_tol=1e-9)


def test_hinged_is_lower_bound():
    by = {(r["name"].rsplit("_", 1)[0], r["support"]): r["lam1"] for r in read()}
    assert SUPPORTS == ("hinged", "clamped")
    assert all(v < by[k[0], "clamped"] for k, v in by.items() if k[1] == "hinged")


def test_load_levels():
    for w in WINGS:
        a, b = station(Reference(), w, 0.3, "limit"), station(Reference(), w, 0.3, "ultimate")
        assert b.air == pytest.approx(1.5 * a.air) and b.crush == pytest.approx(2.25 * a.crush)


def test_reported_accuracy():
    m = json.loads((DATA / "surrogate_metrics.json").read_text())
    for s in SUPPORTS:
        assert m[f"{s}/holes/Lam"]["test_unseen_ribs"]["mape_pct"] < 5


def test_designs_confirmed_by_ansys():
    for d in json.loads((DATA / "designs.json").read_text()):
        for kind in ("solid", "holed"):
            assert d["gauge"][kind]["fe_lam"] >= 1


def test_commands_exist():
    import tomllib
    from importlib import import_module
    for target in tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())["project"]["scripts"].values():
        mod, fn = target.split(":")
        assert callable(getattr(import_module(mod), fn))
