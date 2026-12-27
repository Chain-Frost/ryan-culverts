# Uncertainty contracts and evaluation

These reusable primitives describe explicit parameter assumptions and evaluate one
sample through the deterministic barrel solver. See the
[uncertainty guide](../uncertainty.md) for scope and provenance requirements.
Study orchestration and design acceptance remain downstream concerns.

Uncertainty values do not have a single static unit: `ParameterBounds.unit`
and `SampledParameter.unit` declare their actual units, validated against
`HydraulicUncertaintyParameter.unit` where the parameter is known. Retain those
values, including the source and parameter identity. The fixed
[field_units](inputs.md#engineering-field-units) schemas do not override this
existing contract. The same canonical labels are used where the quantities
also appear in a fixed input or result record.

::: culvert_solver
    options:
      members:
        - HydraulicUncertaintyParameter
        - HydraulicUncertaintyUnit
        - ParameterBounds
        - BoundedParameterSpec
        - UniformParameterSpec
        - SampledParameter
        - HydraulicSample
        - EvaluationFailureKind
        - HydraulicEvaluationFailure
        - BarrelUncertaintyEvaluation
        - sample_bounded_parameter
        - sample_uniform_parameter
        - evaluate_barrel_sample
      show_root_heading: false
      heading_level: 2
