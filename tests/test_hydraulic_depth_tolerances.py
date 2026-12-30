"""Regression coverage for the numerical policy used by hydraulic depth roots."""

from unittest.mock import patch

from culvert_solver import (
    CircularGeometry,
    RectangularChannel,
    RootTolerances,
    calculate_channel_normal_depth,
    calculate_critical_depth,
    calculate_normal_depth,
    calculate_sequent_depth,
)
from culvert_solver.channel import uniform
from culvert_solver.hydraulics import critical, momentum, normal


def test_hydraulic_depth_roots_share_the_default_tolerances() -> None:
    geometry = CircularGeometry(diameter=1.2)
    section = RectangularChannel(2.0)
    with (
        patch.object(critical, "solve_brent", wraps=critical.solve_brent) as critical_root,
        patch.object(normal, "solve_brent", wraps=normal.solve_brent) as normal_root,
        patch.object(uniform, "solve_brent", wraps=uniform.solve_brent) as channel_root,
        patch.object(momentum, "solve_bracketed", wraps=momentum.solve_bracketed) as sequent_root,
    ):
        calculate_critical_depth(geometry, 1.0)
        calculate_normal_depth(geometry, 1.0, 0.002, 0.013)
        calculate_channel_normal_depth(section, 1.0, 0.002, 0.013)
        assert calculate_sequent_depth(geometry, 1.0, 0.414) is not None

        assert critical_root.call_args is not None
        default = critical_root.call_args.kwargs["tolerances"]
        assert default == RootTolerances(x_abs=1e-7, x_rel=1e-9)
        for root in (normal_root, channel_root, sequent_root):
            assert root.call_args is not None
            assert root.call_args.kwargs["tolerances"] is default

        override = RootTolerances(x_abs=1e-8, x_rel=1e-10)
        calculate_critical_depth(geometry, 1.0, tolerances=override)
        calculate_normal_depth(geometry, 1.0, 0.002, 0.013, tolerances=override)
        calculate_channel_normal_depth(section, 1.0, 0.002, 0.013, tolerances=override)
        for root in (critical_root, normal_root, channel_root):
            assert root.call_args is not None
            assert root.call_args.kwargs["tolerances"] is override
