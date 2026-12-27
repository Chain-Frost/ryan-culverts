"""Fixed engineering metadata contracts and coverage of public numerical fields."""

import inspect
import re
from dataclasses import fields, is_dataclass

import pytest

import culvert_solver as cs

# These public values already carry specific units or depend on a numerical
# calculation context. Do not assign an arbitrary engineering unit to them.
_VARIABLE_UNITS: dict[type[object], set[str]] = {
    cs.ParameterBounds: {"lower", "upper"},
    cs.SampledParameter: {"value"},
    cs.RootResult: {"root", "residual", "bracket"},
    cs.RootTolerances: {"x_abs", "residual_abs"},
    cs.HydraulicEvaluationFailure: {"bracket"},
}


def test_engineering_metadata_covers_public_fixed_float_fields_and_properties() -> None:
    for name in cs.__all__:
        candidate: object = getattr(cs, name)
        if not isinstance(candidate, type):
            continue
        model: type[object] = candidate
        try:
            units = cs.field_units(model)
        except KeyError:
            units = {}
        physical_fields: set[str] = set()
        annotated_fields: set[str] = set()
        for key, member in inspect.getmembers(model):
            if isinstance(member, property) and member.fget is not None:
                if re.search(r"\bfloat\b", str(inspect.signature(member.fget).return_annotation)):
                    physical_fields.add(key)
                annotated_fields.add(key)
        variable = _VARIABLE_UNITS.get(model, set())
        if is_dataclass(model):
            for field in fields(model):
                annotated_fields.add(field.name)
                if re.search(r"\bfloat\b", str(field.type)):
                    physical_fields.add(field.name)
        assert variable <= physical_fields, name
        assert not (variable & units.keys()), name
        assert not (physical_fields - variable - units.keys()), name
        assert not (units.keys() - annotated_fields), name


def test_unit_metadata_is_shared_immutable_and_does_not_modify_solver() -> None:
    schema = cs.field_units(cs.CulvertBarrel)
    assert schema is cs.field_units(cs.CulvertBarrel)
    with pytest.raises(TypeError):
        schema["length"] = "mm"  # pyright: ignore[reportIndexIssue]

    barrel = cs.CulvertBarrel(
        geometry=cs.CircularGeometry.from_mm(1000),
        length=20.0,
        inlet_invert=10.0,
        outlet_invert=9.8,
        roughness=0.013,
        material=cs.CONCRETE_PIPE,
    )
    assert barrel.geometry.span == pytest.approx(1.0)
    before = cs.solve_barrel_hydraulics(barrel, discharge=1.0, tailwater=9.8)
    result_units = cs.field_units(type(before))
    assert result_units["discharge"] == "m3/s"
    assert result_units["headwater_elevation"] == "m"
    after = cs.solve_barrel_hydraulics(barrel, discharge=1.0, tailwater=9.8)
    assert before == after
    assert "field_units" not in {field.name for field in fields(before)}


def test_distinct_engineering_contracts_and_source_unit_exceptions() -> None:
    assert cs.field_units(cs.CulvertBarrel)["slope"] == "m/m"
    assert cs.field_units(cs.TrapezoidalChannel)["left_side_slope"] == "1"
    assert cs.field_units(cs.NormalDepthResult)["conveyance"] == "m^(8/3)"
    assert cs.field_units(cs.ChannelNormalDepthResult)["conveyance"] == "m3/s"
    assert cs.field_units(cs.ChannelNormalDepthResult)["section_factor"] == "m^(8/3)"
    segment = cs.field_units(cs.RoadwayOvertoppingSegmentResult)
    assert segment["discharge"] == "m3/s"
    assert segment["unit_discharge"] == "m2/s"
    assert segment["effective_discharge_coefficient"] == "m^(1/2)/s"
    assert cs.field_units(cs.RoadwayWeir)["discharge_coefficient"] == "m^(1/2)/s"
    assert cs.field_units(cs.Hy8ConcreteOvalSize)["span_in"] == "in"
    assert cs.field_units(cs.Hy8ConcreteOvalSize)["area_ft2"] == "ft2"
    assert cs.field_units(cs.Hy8ConcreteOvalGeometry)["span"] == "m"
    assert cs.field_units(cs.Hy8ConcreteOvalGeometry)["shape_db_area_difference_percent"] == "%"
    assert cs.field_units(cs.CspManningEntry)["nominal_diameter_mm"] == "mm"
    assert cs.field_units(cs.ModernBoxInlet)["headwall_skew_degrees"] == "degree"


def test_uncertainty_keeps_explicit_units_and_unknowns_are_not_dimensionless() -> None:
    with pytest.raises(KeyError):
        cs.field_units(cs.ParameterBounds)
    with pytest.raises(KeyError):
        cs.field_units(cs.SampledParameter)
    with pytest.raises(KeyError):
        cs.field_units(object)
    assert (
        cs.field_units(cs.CulvertBarrel)["roughness"] == cs.HydraulicUncertaintyParameter.MANNING_ROUGHNESS.unit.value
    )
    assert (
        cs.field_units(cs.BarrelHydraulicResult)["discharge"] == cs.HydraulicUncertaintyParameter.DISCHARGE.unit.value
    )
    assert cs.field_units(cs.BarrelHydraulicResult)["tailwater_elevation"] == (
        cs.HydraulicUncertaintyParameter.TAILWATER_ELEVATION.unit.value
    )
    assert (
        cs.field_units(cs.EntranceLossCoefficient)["ke"]
        == cs.HydraulicUncertaintyParameter.ENTRANCE_LOSS_COEFFICIENT.unit.value
    )
    assert "x_abs" not in cs.field_units(cs.RootTolerances)
