"""Offline verification of the generated HY-8 concrete oval catalogue."""

from __future__ import annotations

import importlib.util
from hashlib import sha256
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "generate_hy8_oval_catalogue", _ROOT / "scripts" / "generate_hy8_oval_catalogue.py"
)
assert _SPEC is not None
assert _SPEC.loader is not None
_generator = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_generator)


def test_snapshot_matches_pinned_run_hy8_source() -> None:
    manifest = _generator.load_manifest()
    assert manifest["source_commit"] == "28e7909afd5ae53c4357380ef70c5f2e482c917d"
    assert manifest["source_sha256"] == "9f66a5854659450f0e3d2e0ea58dc1ec6d7404b9d812551059cbd48705d63bed"
    assert manifest["run_hy8_version"] == "2026.10.05.1"
    assert manifest["hy8_version"] == "8.0.1.2"
    assert manifest["shapedb_sha256"] == "2479e9444feaff529313e18a1b26fc2de4f6b6c541db58477da6bebc602164a7"
    _generator.check_catalogue(_generator.OUTPUT.read_text(encoding="utf-8"), manifest)


@pytest.mark.parametrize(
    ("original", "changed", "error"),
    [
        ("Source-pinned HY-8 8.0.1.2", "Source-pinned HY-8 8.0.2.0", "header differs"),
        ("9f66a5854659450f", "0f66a5854659450f", "header differs"),
        ("6.090000152587891", "6.09", "rows differ"),
        ("        22,\n        180,", "        23,\n        180,", "rows differ"),
    ],
)
def test_snapshot_check_rejects_drift(original: str, changed: str, error: str) -> None:
    manifest = _generator.load_manifest()
    snapshot = _generator.OUTPUT.read_text(encoding="utf-8")
    assert original in snapshot
    with pytest.raises(ValueError, match=error):
        _generator.check_catalogue(snapshot.replace(original, changed, 1), manifest)


def test_generation_rejects_unpinned_input_before_parsing() -> None:
    with pytest.raises(ValueError, match="Source SHA-256 does not match"):
        _generator.render_catalogue(b"invalid Python source", _generator.load_manifest())


def test_generation_copies_named_concrete_fields_in_runtime_order() -> None:
    manifest = _generator.load_manifest()
    source = f'''"""Version-pinned HY-8 {manifest["hy8_version"]} elliptical size catalogues.

The source database SHA-256 is
{manifest["shapedb_sha256"]}.
"""
ELLIPSE_CONCRETE_SOURCE_PATH = {manifest["shapedb_path"]!r}
CONCRETE_ELLIPSE_CATALOGUE: tuple[EllipticalCatalogueSize, ...] = (
    EllipticalCatalogueSize(
        area_ft2=3.5,
        tr_in=7.25,
        cr_in=4.75,
        b_in=5,
        span_in=12,
        row_index_zero_based=0,
        rise_in=10,
        br_in=8.5,
        manning_n=0.01,
    ),
)
STEEL_OR_ALUMINUM_ELLIPSE_CATALOGUE = (__import__("must_not_execute"),)
'''.encode()
    manifest["source_sha256"] = sha256(source).hexdigest()
    snapshot = _generator.render_catalogue(source, manifest)
    assert snapshot.endswith(
        """
    Hy8ConcreteOvalSize(
        0,
        12,
        10,
        3.5,
        8.5,
        7.25,
        4.75,
        5,
        0.01,
    ),
)
"""
    )
