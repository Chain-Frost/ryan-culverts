# Hydraulic methods

Lower-level public calculations for applications that need to assemble or inspect a
hydraulic workflow explicitly. All dimensions and hydraulic values use SI units.

The [computational basis](../computational_basis.md) records the adopted
[FHWA HDS-5](https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf)
equations, project extensions and validation limits.

- For [inlet control](../computational_basis.md#empirical-relationships-and-transition-policy),
  match the entrance geometry to the chart, scale and equation form before using
  Appendix A. The [modern box fit](../research/fhwa_box_inlets.md) uses a different
  discharge parameter and a narrower headwater range.
- For [outlet control](../computational_basis.md#outlet-losses-and-profile-requirements),
  use a resolved downstream elevation. Check the velocity assumption behind the
  exit loss and the selected profile before adopting a full-flow candidate.

For circular corrugated steel pipe (CSP), the standalone inlet calculation
and the [configured solver](inputs.md#selecting-a-physical-entrance) both default
to a projecting inlet (Chart 2, Scale 3). To reproduce the former standalone
headwall default (Chart 2, Scale 1), pass `coefficients=CIRCULAR_CMP_HEADWALL`
to `calculate_inlet_control_headwater` or set `inlet_coefficients` on the
barrel. An explicit function argument takes precedence over the barrel setting.
A standard typed loss on the barrel can also identify the inlet when both
inlet arguments are absent. A numeric loss alone cannot identify an inlet.

::: culvert_solver
    options:
      members:
        - calculate_inlet_control_headwater
        - calculate_modern_box_inlet_headwater
        - unsubmerged_headwater_form_1
        - unsubmerged_headwater_form_2
        - submerged_headwater
        - transition_headwater
        - flow_parameter
        - calculate_full_flow_outlet_headwater
        - calculate_partial_flow_outlet_headwater
        - calculate_downstream_full_flow_length
        - calculate_entrance_loss
        - calculate_friction_loss
        - calculate_exit_loss
        - calculate_total_head_loss
        - compute_backwater_profile
        - compute_inlet_control_s2_profile
        - compute_steep_inlet_control_profile
        - calculate_roadway_overtopping
        - calculate_critical_depth
        - calculate_normal_depth
        - calculate_channel_normal_depth
        - calculate_sequent_depth
        - cross_section_velocity
        - velocity_head
        - specific_energy
        - water_surface_elevation_from_energy_grade
        - froude_number
        - hydraulic_radius
        - manning_discharge
        - manning_friction_slope
        - friction_head_loss
        - minor_head_loss
        - hydrostatic_pressure_moment
        - momentum_function
        - dimension_mm_to_m
        - solve_bracketed
        - solve_brent
        - resolve_inlet_coefficients
        - resolve_modern_box_inlet_coefficients
        - resolve_entrance_loss_coefficient
        - resolve_exit_loss_coefficient
        - resolve_manning_roughness
        - resolve_csp_manning_roughness
      show_root_heading: false
      heading_level: 2
