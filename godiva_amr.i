god_radius = 8.73 #cm, I believe
# god_radius = 16
[Mesh]
  [sphere]
    type = SphereMeshGenerator
    radius = ${god_radius}
    nr = 2
  []
  [rename_boundary]
    type = RenameBoundaryGenerator
    input = sphere
    old_boundary = '0'
    new_boundary = 'outer'
  []
[]

[Problem]
  type = OpenMCCellAverageProblem
  power = 100.0 # Watts
  source_rate_normalization = kappa_fission

  assume_separate_tallies = true
  skip_statepoint = true

  [Tallies]
    [mesh_tally_owen]
      type = MeshTally
      score = 'kappa_fission flux fission'
      output = 'unrelaxed_tally_std_dev unrelaxed_tally_rel_error'
      normalize_by_global_tally = false
    []
  []
[]

[Executioner]
  type = Steady
[]

[Postprocessors]
  [max_rel_err]
    type = TallyRelativeError
    value_type = max
    tally_score = kappa_fission
  []
  [min_rel_err]
    type = TallyRelativeError
    value_type = min
    tally_score = kappa_fission
  []
  [avg_rel_err]
    type = TallyRelativeError
    value_type = average
    tally_score = kappa_fission
  []
  [num_elem]
    type = NumElements
    elem_fiter = active
  []
  [sim_time]
    type = OpenMCWallTime
    accumulate_time = false
    time_type = 'total_simulation_time'
  []
[]

[Functions]
  [is_adapted]
    type = ParsedFunction
    symbol_values = 'num_elem'
    symbol_names = 'num_elem'
    expression = 'num_elem > 448'
  []
[]

[AuxVariables]
  [tally_init]
    family = MONOMIAL
    order = CONSTANT
  []
  [tally_diff]
    family = MONOMIAL
    order = CONSTANT
  []
  [kevin_fom]
    family = MONOMIAL
    order = CONSTANT
  []
[]

[AuxKernels]
  [record_init_tally]
    type = CopyValueAux
    variable = tally_init
    source = kappa_fission
    execute_on = 'TIMESTEP_END'
  []
  [compare_to_init]
    type = ParsedAux
    variable = tally_diff
    coupled_variables = 'tally_init kappa_fission'
    expression = 'abs(kappa_fission - tally_init) / tally_init'
    execute_on = 'TIMESTEP_END'
  []
  [calc_fom]
    type = ParsedAux
    variable = kevin_fom
    coupled_variables = 'tally_diff kappa_fission_rel_error'
    functor_names = 'sim_time'
    # postprocessor_names = 'sim_time'
    expression = 'tally_diff / (sim_time * kappa_fission_rel_error)'
    execute_on = 'TIMESTEP_END FINAL'
  []
[]

[Controls]
  [disable_init_tally]
    # type = TimePeriod
    type = ConditionalFunctionEnableControl
    conditional_function = is_adapted
    disable_objects = 'AuxKernel::record_init_tally'
    # start_time = 1e-12 # Arbitrarily low value
    execute_on = 'TIMESTEP_END'
  []
[]

[Adaptivity]
  marker = error_combo
  # marker = include_edges
  steps = 2

  [Indicators]
    [optical_depth]
      type = ElementOpticalDepthIndicator
      rxn_rate = 'fission'
      h_type = 'max'
    []
  []
  [Markers]
    # [debug_edge]
    #   type = BoundaryMarker
    #   next_to = 'outer'
    #   mark = REFINE
    # []
    [depth_frac]
      type = ErrorFractionMarker
      indicator = optical_depth
      refine = 0.6
      coarsen = 0.0
    []
    [rel_error]
      type = ValueThresholdMarker
      invert = true
      coarsen = 1e-1
      refine = 5e-2
      variable = kappa_fission_rel_error
      third_state = DO_NOTHING
    []
    [error_combo]
      type = BooleanComboMarker
      # Only refine iff the relative error is sufficiently low AND the optical depth is
      # sufficiently large.
      refine_markers = 'rel_error depth_frac'
      # Coarsen based exclusively on relative error.
      coarsen_markers = 'rel_error'
      boolean_operator = and
    []
    # [include_edges]
    #   type = BooleanComboMarker
    #   refine_markers = 'error_combo debug_edge'
    #   coarsen_markers = 'error_combo'
    #   boolean_operator = or
    # []
  []
[]

[UserObjects]
  [refine_edges_uo]
    type = MoveNodesToSphere
    center = '0 0 0'
    radius = ${god_radius}
    boundary = 'outer'
  []
[]

[VectorPostprocessors]
  [fom_values]
    type = ElementValueSampler
    variable = kevin_fom
    sort_by = id
  []
[]

[Outputs]
  execute_on = "timestep_end"
  exodus = true
  csv = true
[]
