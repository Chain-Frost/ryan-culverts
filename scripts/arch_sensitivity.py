"""Screen ShapeDB pipe-arch exceptions and compare section hydraulics at fixed flows."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import cast

from culvert_solver import (
    CrossSectionGeometry,
    GeometryShape,
    InvalidInputError,
    PipeArchGeometry,
    TabulatedGeometry,
    calculate_critical_depth,
    calculate_normal_depth,
)

INCH_M = 0.0254
SQUARE_FOOT_M2 = 0.09290304
SLOPE = 0.01
ROUGHNESS = 0.024
FLOW_RATIOS = (0.05, 0.25, 0.50, 0.75, 0.95, 1.00, 1.05, 1.15, 1.25)
FAMILIES = {
    "Arch, Open Bottom": GeometryShape.OPEN_BOTTOM_ARCH,
    "Concrete Open-Bottom Arch": GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH,
    "High-Profile Arch": GeometryShape.HIGH_PROFILE_ARCH,
    "Low-Profile Arch": GeometryShape.LOW_PROFILE_ARCH,
    "Metal Box": GeometryShape.METAL_BOX,
}

Row = dict[str, str]
ReportRow = dict[str, str | int | float | bool | None]


def read_csv(path: Path) -> list[Row]:
    """Load a CSV from the companion audit."""
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[ReportRow]) -> None:
    """Write the full diagnostics in input order."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def source_b_section(span: float, rise: float, side_height: float, corner: float) -> PipeArchGeometry:
    """Hold source span, rise, B and Cr fixed and derive both tangent axial radii."""
    offset = span / 2 - corner
    if offset <= 0 or min(side_height, rise - side_height) <= corner:
        msg = "Source B/Cr and outline cannot define positive finite axial radii."
        raise InvalidInputError(msg)

    def axial_radius(height: float) -> float:
        return (offset**2 + (height - corner) * (height + corner)) / (2 * (height - corner))

    return PipeArchGeometry(
        rise=rise,
        bottom_radius=axial_radius(side_height),
        top_radius=axial_radius(rise - side_height),
        corner_radius=corner,
    )


def identity(row: Row) -> ReportRow:
    """Identify one record irrespective of duplicate nominal dimensions."""
    return {key: row[key] for key in ("family", "material", "table_path", "row_index_zero_based")}


def points(row: Row, key: str) -> list[tuple[float, float]]:
    """Load the ordered source coordinates from one envelope."""
    values = cast("list[list[float]]", json.loads(row[key]))
    return [(x, y) for x, y in values]


def envelopes(row: Row, *, x_scale: float = 1, y_scale: float = 1) -> TabulatedGeometry:
    """Represent the sampled polygon, optionally scaling separately in x and y."""

    def coordinates(key: str) -> list[tuple[float, float]]:
        return [(x * x_scale, y * y_scale) for x, y in points(row, key)]

    return TabulatedGeometry.from_envelopes(
        coordinates("upper_m"), coordinates("lower_m"), shape=FAMILIES[row["family"]], source=row["table_path"]
    )


def full_uniform_flow(section: CrossSectionGeometry) -> float:
    """Evaluate the Manning discharge at the full-section hydraulic radius."""
    return section.area_full * section.hydraulic_radius_full ** (2 / 3) * math.sqrt(SLOPE) / ROUGHNESS


def compare(
    row: ReportRow,
    model: str,
    reference: CrossSectionGeometry,
    alternative: CrossSectionGeometry,
) -> list[ReportRow]:
    """Compare depth, velocity and normal-flow availability at identical discharges."""
    results: list[ReportRow] = []
    reference_full = full_uniform_flow(reference)
    alternative_full = full_uniform_flow(alternative)
    for ratio in FLOW_RATIOS:
        flow = ratio * reference_full
        base_normal = calculate_normal_depth(reference, flow, SLOPE, ROUGHNESS)
        alternate_normal = calculate_normal_depth(alternative, flow, SLOPE, ROUGHNESS)
        base_critical = calculate_critical_depth(reference, flow)
        alternate_critical = calculate_critical_depth(alternative, flow)
        # The normal-depth API returns a crown placeholder if capacity is exceeded.
        both_open = not (base_normal.capacity_exceeded or alternate_normal.capacity_exceeded)
        results.append(
            {
                **row,
                "comparison": model,
                "reference_full_uniform_m3_s": reference_full,
                "alternative_full_uniform_m3_s": alternative_full,
                "q_ratio": ratio,
                "q_m3_s": flow,
                "reference_normal_capacity_exceeded": base_normal.capacity_exceeded,
                "alternative_normal_capacity_exceeded": alternate_normal.capacity_exceeded,
                "reference_critical_depth_m": base_critical.depth,
                "alternative_critical_depth_m": alternate_critical.depth,
                "reference_critical_at_crown": base_critical.is_submerged,
                "alternative_critical_at_crown": alternate_critical.is_submerged,
                "delta_critical_m": (
                    alternate_critical.depth - base_critical.depth
                    if not (base_critical.is_submerged or alternate_critical.is_submerged)
                    else None
                ),
                "reference_normal_depth_m": base_normal.depth if not base_normal.capacity_exceeded else None,
                "alternative_normal_depth_m": alternate_normal.depth
                if not alternate_normal.capacity_exceeded
                else None,
                "delta_normal_m": alternate_normal.depth - base_normal.depth if both_open else None,
                "reference_normal_velocity_m_s": base_normal.velocity if not base_normal.capacity_exceeded else None,
                "alternative_normal_velocity_m_s": (
                    alternate_normal.velocity if not alternate_normal.capacity_exceeded else None
                ),
                "delta_normal_velocity_m_s": alternate_normal.velocity - base_normal.velocity if both_open else None,
            }
        )
    return results


def pipe_study(rows: list[Row], profiles: list[Row]) -> tuple[list[ReportRow], list[ReportRow]]:
    """Retain all exceptions and compare hydraulic outputs where both models exist."""
    geometry: list[ReportRow] = []
    flows: list[ReportRow] = []
    by_source = {(row["table_path"], row["row_index_zero_based"]): row for row in profiles}
    for row in rows:
        profile = by_source[row["table_path"], row["row_index_zero_based"]]
        span, rise, b, bottom, top, corner = (
            float(row[f"{key}_in"]) * INCH_M for key in ("span", "rise", "b", "br", "tr", "cr")
        )
        report: ReportRow = {
            **row,
            "b_fit_rejection": None,
            "b_fit_br_change_pct": None,
            "b_fit_tr_change_pct": None,
            "b_fit_area_error_pct": None,
            "b_fit_max_half_width_error_m": None,
        }
        geometry.append(report)
        try:
            fitted = source_b_section(span, rise, b, corner)
        except InvalidInputError as error:
            report["b_fit_rejection"] = str(error)
            continue
        report["b_fit_br_change_pct"] = 100 * (fitted.bottom_radius / bottom - 1)
        report["b_fit_tr_change_pct"] = 100 * (fitted.top_radius / top - 1)
        report["b_fit_area_error_pct"] = 100 * (fitted.area_full / (float(row["area_ft2"]) * SQUARE_FOOT_M2) - 1)
        report["b_fit_max_half_width_error_m"] = max(
            abs(abs(x - span / 2) - fitted.top_width(max(0.0, min(rise, y))) / 2)
            for x, y in points(profile, "upper_m") + points(profile, "lower_m")
        )
        if row["tangent_status"] != "outside_tangent_domain":
            native_radii = PipeArchGeometry(rise=rise, bottom_radius=bottom, top_radius=top, corner_radius=corner)
            flows.extend(
                compare(identity({**row, "family": "Pipe Arch"}), "source_b_vs_source_radii", native_radii, fitted)
            )
    return geometry, flows


def catalogue_study(rows: list[Row]) -> tuple[list[ReportRow], list[ReportRow]]:
    """Compare the sampled and nominal-scaled profiles and retain all exclusions."""
    exclusions: list[ReportRow] = []
    flows: list[ReportRow] = []
    for row in rows:
        if row["family"] not in FAMILIES:
            continue
        source = identity(row)
        if row["geometry_flags"]:
            exclusions.append({**source, "reason": row["geometry_flags"]})
            continue
        try:
            reference = envelopes(row)
            alternative = envelopes(
                row,
                x_scale=float(row["nominal_span_m"]) / reference.span,
                y_scale=float(row["nominal_rise_m"]) / reference.rise,
            )
        except InvalidInputError as error:
            exclusions.append({**source, "reason": str(error)})
            continue
        flows.extend(compare(source, "nominal_outline_vs_sampled", reference, alternative))
    return exclusions, flows


def main() -> None:
    """Read the pinned source audit outputs and write per-row studies."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True, help="Directory from audit_shapedb_profiles.py")
    parser.add_argument("--output", type=Path, required=True, help="Directory for the study CSVs")
    args = parser.parse_args()
    audit = cast("Path", args.audit)
    output = cast("Path", args.output)
    profiles = read_csv(audit / "profiles.csv")
    geometry, pipe_flows = pipe_study(read_csv(audit / "pipe_arch_exceptions.csv"), profiles)
    exclusions, other_flows = catalogue_study(profiles)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "pipe_arch_b_screen.csv", geometry)
    write_csv(output / "arch_box_exclusions.csv", exclusions)
    write_csv(output / "arch_sensitivity.csv", pipe_flows + other_flows)
    print(
        f"{len(geometry)} pipe-arch exceptions, {len(exclusions)} non-pipe exclusions, "
        f"{len(pipe_flows) + len(other_flows)} flow comparisons"
    )


if __name__ == "__main__":
    main()
