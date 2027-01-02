"""Check diagnostic reconstructions and fixed-discharge comparisons."""

import pytest

from culvert_solver import InvalidInputError, PipeArchGeometry, RectangularGeometry
from scripts.arch_sensitivity import FLOW_RATIOS, compare, full_uniform_flow, source_b_section


def test_source_b_reconstructs_tangent_outline() -> None:
    """Recover known radii from a section with corner centre at 2 m."""
    reference = PipeArchGeometry(rise=4.5, bottom_radius=6.0, top_radius=4.75, corner_radius=1.0)
    fitted = source_b_section(span=8.0, rise=4.5, side_height=2.0, corner=1.0)

    assert fitted.span == pytest.approx(reference.span)
    assert fitted.bottom_radius == pytest.approx(reference.bottom_radius)
    assert fitted.top_radius == pytest.approx(reference.top_radius)
    assert fitted.top_width(2.0) == pytest.approx(reference.span)
    assert fitted.area_full == pytest.approx(reference.area_full)


def test_source_b_rejects_singular_axial_radius() -> None:
    """A side height equal to the corner radius cannot define a finite axial radius."""
    with pytest.raises(InvalidInputError, match="positive finite axial radii"):
        source_b_section(span=8.0, rise=4.5, side_height=1.0, corner=1.0)


def test_compare_uses_identical_flows_and_omits_unavailable_normal_depth() -> None:
    """A smaller section needs more depth until uniform flow becomes unavailable."""
    reference = RectangularGeometry(span=4, rise=2)
    alternative = RectangularGeometry(span=3, rise=2)
    results = compare({}, "test", reference, alternative)
    assert [row["q_m3_s"] for row in results] == pytest.approx(
        [ratio * full_uniform_flow(reference) for ratio in FLOW_RATIOS]
    )
    delta = results[0]["delta_normal_m"]
    assert isinstance(delta, float)
    assert delta > 0
    assert results[-1]["alternative_normal_capacity_exceeded"] is True
    assert results[-1]["delta_normal_m"] is None
    assert results[-1]["delta_normal_velocity_m_s"] is None
