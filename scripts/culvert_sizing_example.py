"""Screen three synthetic culvert sizes and compare one with a retained HY-8 run."""

from __future__ import annotations

import csv
from pathlib import Path

import culvert_solver as cs
from scripts.hy8_local_cases import STANDARD_CASES

CASE = next(case for case in STANDARD_CASES if case.case_id == "cc-mid-q-low-tw")
MATRIX = Path(__file__).resolve().parents[1] / "docs" / "validation_data" / "hy8_8_0_1_2_matrix.csv"
DIAMETERS_M = (0.9, 1.0, 1.2)
HEADWATER_LIMIT_M = 10.80


def solve_trial(diameter_m: float) -> cs.BarrelHydraulicResult:
    """Solve the single circular concrete barrel at the benchmark flow and tailwater."""
    barrel = cs.CulvertBarrel(
        geometry=cs.CircularGeometry(diameter=diameter_m),
        material=cs.CONCRETE_PIPE,
        length=CASE.length,
        inlet_invert=CASE.inlet_invert,
        outlet_invert=CASE.outlet_invert,
        roughness=CASE.roughness,
        inlet_coefficients=cs.CIRCULAR_CONCRETE_SQUARE_EDGE,
        entrance_loss_coefficient=cs.PIPE_LOSS_SQUARE_EDGE,
    )
    return cs.solve_barrel_hydraulics(barrel, discharge=CASE.discharge, tailwater=CASE.tailwater)


def passes_screen(result: cs.BarrelHydraulicResult) -> bool:
    """Apply the example's warning-free result and headwater criteria."""
    return (
        result.status == cs.HydraulicResultStatus.VALID
        and not result.roughness_notices
        and result.headwater_elevation <= HEADWATER_LIMIT_M
    )


def main() -> None:
    """Print the trial results and compare the smallest passing diameter."""
    passing: list[tuple[float, cs.BarrelHydraulicResult]] = []
    for diameter_m in DIAMETERS_M:
        result = solve_trial(diameter_m)
        passes = passes_screen(result)
        print(
            f"{diameter_m:.2f} m: HW {result.headwater_elevation:.3f} m, "
            f"{result.regime.value}, {result.status.value}, {'passes' if passes else 'fails'}"
        )
        if passes:
            passing.append((diameter_m, result))

    if not passing:
        print("No trial meets the synthetic screen.")
        return

    diameter_m, result = min(passing, key=lambda trial: trial[0])
    print(f"Smallest passing trial: {diameter_m:.2f} m")
    if diameter_m != CASE.span:
        print("The retained HY-8 row covers a different diameter.")
        return

    with MATRIX.open(encoding="utf-8", newline="") as stream:
        (reference,) = (row for row in csv.DictReader(stream) if row["case_id"] == CASE.case_id)
    if float(reference["discharge_m3s"]) != CASE.discharge or float(reference["tailwater_m"]) != CASE.tailwater:
        msg = f"Retained flow or tailwater does not match {CASE.case_id}."
        raise ValueError(msg)

    hy8_headwater = float(reference["hy8_headwater_m"])
    hy8_velocity = float(reference["hy8_velocity_ms"])
    headwater_difference = result.headwater_elevation - hy8_headwater
    velocity_difference = result.velocity_outlet - hy8_velocity
    print(f"Retained HY-8 8.0.1.2 row: {CASE.case_id}, {reference['hy8_flow_type']}")
    print(
        f"HW: {result.headwater_elevation:.3f} m vs {hy8_headwater:.2f} m (local minus HY-8 {headwater_difference:+.3f} m)"
    )
    print(
        f"Outlet velocity: {result.velocity_outlet:.3f} m/s vs {hy8_velocity:.2f} m/s (local minus HY-8 {velocity_difference:+.3f} m/s)"
    )


if __name__ == "__main__":
    main()
