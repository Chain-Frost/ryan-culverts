"""Verify the evidence catalogue and an independently derived critical-flow case."""

import math
from pathlib import Path

import pytest

from culvert_solver import (
    CAPABILITY_EVIDENCE,
    HorizontalEllipseGeometry,
    SourceRole,
    VerificationLevel,
    calculate_critical_depth,
)
from scripts.engineering_reference import EVIDENCE_MARKER, on_page_markdown

_ROOT = Path(__file__).resolve().parents[1]


def test_capability_evidence_is_linked_to_sources_tests_and_documentation() -> None:
    assert len({item.capability for item in CAPABILITY_EVIDENCE}) == len(CAPABILITY_EVIDENCE)
    page = (_ROOT / "docs" / "validation.md").read_text(encoding="utf-8")
    assert page.count(EVIDENCE_MARKER) == 1
    rendered = on_page_markdown(page)
    assert EVIDENCE_MARKER not in rendered
    levels: set[VerificationLevel] = set()
    for item in CAPABILITY_EVIDENCE:
        assert item.applicability
        assert item.sources
        assert item.verification
        assert item.capability.replace("_", " ") in rendered
        for source in item.sources:
            assert isinstance(source.role, SourceRole)
            assert source.reference.locator in rendered
            assert source.reference.applicability in rendered
        for verification in item.verification:
            levels.add(verification.level)
            assert verification.limitation in rendered
            assert verification.locators
            for locator in verification.locators:
                if locator.startswith("https://"):
                    assert verification.level == VerificationLevel.V0
                else:
                    path, _, case = locator.partition("::")
                    test_file = _ROOT / path
                    assert test_file.is_file()
                    if case:
                        assert f"def {case}(" in test_file.read_text(encoding="utf-8")
    assert levels == {VerificationLevel.V0, VerificationLevel.V1, VerificationLevel.V2, VerificationLevel.V3}


@pytest.mark.parametrize("length_scale", [0.25, 1.0, 4.0])
def test_elliptical_quarter_depth_critical_flow(length_scale: float) -> None:
    a, b, gravity = 1.1, 0.65, 9.81
    geometry = HorizontalEllipseGeometry(span=2 * a * length_scale, rise=2 * b * length_scale)
    area = a * b * (math.pi / 3 - math.sqrt(3) / 4)
    top_width = a * math.sqrt(3)
    expected_depth = b / 2
    discharge = math.sqrt(gravity * area**3 / top_width)

    result = calculate_critical_depth(geometry, discharge * length_scale**2.5, g=gravity)

    assert result.convergence is not None
    assert not result.is_submerged
    assert result.depth == pytest.approx(length_scale * expected_depth, rel=0, abs=2e-7)
    assert result.specific_energy == pytest.approx(
        length_scale * (expected_depth + area / (2 * top_width)), rel=0, abs=2e-7
    )
    assert result.froude_number == pytest.approx(1, rel=0, abs=2e-6 / length_scale)
