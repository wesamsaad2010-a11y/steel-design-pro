import '../../core/units.dart';
import '../../l10n/app_localizations.dart';

/// How a field is entered and converted between display and engine units.
enum Conv { force, dim, stress, none }

enum Kind { number, integer, toggle, choice }

class FieldSpec {
  const FieldSpec(
    this.key,
    this.kind, {
    this.conv = Conv.none,
    this.options = const [],
    this.allowZero = false,
  });

  final String key;
  final Kind kind;
  final Conv conv;
  final List<String> options;

  /// Number fields: zero is accepted (forces that may be absent).
  final bool allowZero;
}

class FieldGroup {
  const FieldGroup(this.title, this.fields);

  /// Label key (see [groupLabel]).
  final String title;
  final List<FieldSpec> fields;
}

const metricBolts = ['M12', 'M16', 'M20', 'M22', 'M24', 'M27', 'M30', 'M36'];
const inchBolts = ['1/2"', '5/8"', '3/4"', '7/8"', '1"', '1-1/8"', '1-1/4"'];
const boltGroups = ['120', '144', '150', '200', 'A307'];
const plateMaterials = ['A36', 'A572-50', 'A992', 'S275', 'S355'];
const rodGrades = ['F1554-36', 'F1554-55', 'F1554-105'];

final double fexxE70 = 70 * mpaPerKsi;

/// Connection types: key used in settings.connections, API path, fields.
class ConnectionType {
  const ConnectionType(this.key, this.path, this.groups);

  final String key;
  final String path;
  final List<FieldGroup> groups;

  Iterable<FieldSpec> get fields => groups.expand((g) => g.fields);
}

FieldSpec _n(String k, Conv c, {bool zero = false}) =>
    FieldSpec(k, Kind.number, conv: c, allowZero: zero);
FieldSpec _i(String k) => FieldSpec(k, Kind.integer);
FieldSpec _b(String k) => FieldSpec(k, Kind.toggle);
FieldSpec _c(String k, List<String> o) => FieldSpec(k, Kind.choice, options: o);

const _boltOptions = [...metricBolts, ...inchBolts];

final connectionTypes = <ConnectionType>[
  ConnectionType('shear_tab', 'shear-tab', [
    FieldGroup('forces', [_n('shear', Conv.force)]),
    FieldGroup('bolts', [
      _c('bolt', _boltOptions),
      _c('bolt_group', boltGroups),
      _b('threads_excluded'),
      _i('bolts'),
      _n('pitch', Conv.dim),
      _b('deformation_considered'),
    ]),
    FieldGroup('plates', [
      _n('plate_thickness', Conv.dim),
      _c('plate_material', plateMaterials),
      _n('edge_vertical', Conv.dim),
      _n('edge_plate', Conv.dim),
      _n('weld_to_bolts', Conv.dim),
      _n('beam_web', Conv.dim),
      _c('beam_material', plateMaterials),
      _n('edge_beam', Conv.dim),
      _n('support_thickness', Conv.dim),
    ]),
    FieldGroup('welds', [_n('weld', Conv.dim), _n('fexx', Conv.stress)]),
  ]),
  ConnectionType('gusset', 'gusset', [
    FieldGroup('forces', [
      _n('tension', Conv.force, zero: true),
      _n('compression', Conv.force, zero: true),
    ]),
    FieldGroup('bolts', [
      _c('bolt', _boltOptions),
      _c('bolt_group', boltGroups),
      _b('threads_excluded'),
      _c('shear_planes', ['1', '2']),
      _i('lines'),
      _i('bolts_per_line'),
      _n('gauge', Conv.dim),
      _n('pitch', Conv.dim),
      _b('slip_critical'),
      _c('surface', ['A', 'B']),
      _b('deformation_considered'),
    ]),
    FieldGroup('plates', [
      _n('gusset_thickness', Conv.dim),
      _c('gusset_material', plateMaterials),
      _n('edge_end', Conv.dim),
      _n('edge_side', Conv.dim),
      _n('unbraced_length', Conv.dim),
      _n('k_factor', Conv.none),
      _n('brace_thickness', Conv.dim),
      _c('brace_material', plateMaterials),
      _n('brace_edge_end', Conv.dim),
      _n('support_thickness', Conv.dim),
    ]),
    FieldGroup('welds', [
      _n('weld', Conv.dim),
      _n('weld_length', Conv.dim),
      _n('weld_angle', Conv.none, zero: true),
      _n('fexx', Conv.stress),
    ]),
  ]),
  ConnectionType('base_plate', 'base-plate', [
    FieldGroup('forces', [
      _n('compression', Conv.force, zero: true),
      _n('tension', Conv.force, zero: true),
      _n('shear', Conv.force, zero: true),
    ]),
    FieldGroup('plates', [
      _n('plate_b', Conv.dim),
      _n('plate_n', Conv.dim),
      _n('plate_thickness', Conv.dim),
    ]),
    FieldGroup('concrete', [
      _n('pedestal_b', Conv.dim),
      _n('pedestal_n', Conv.dim),
      _n('fc', Conv.stress),
    ]),
    FieldGroup('rods', [
      _i('rods'),
      _n('rod_diameter', Conv.dim),
      _c('rod_grade', rodGrades),
      _b('shear_by_rods'),
    ]),
  ]),
];

/// Defaults in engine units (N, mm, MPa).
Map<String, dynamic> connectionDefaults(String type) => switch (type) {
  'shear_tab' => {
    'shear': 100e3,
    'bolt': 'M20',
    'bolt_group': '120',
    'threads_excluded': false,
    'bolts': 3,
    'pitch': 75.0,
    'deformation_considered': true,
    'plate_thickness': 10.0,
    'plate_material': 'A572-50',
    'edge_vertical': 40.0,
    'edge_plate': 40.0,
    'weld_to_bolts': 75.0,
    'beam_web': 8.0,
    'beam_material': 'A992',
    'edge_beam': 40.0,
    'support_thickness': 12.0,
    'weld': 6.0,
    'fexx': fexxE70,
  },
  'gusset' => {
    'tension': 300e3,
    'compression': 0.0,
    'bolt': 'M20',
    'bolt_group': '120',
    'threads_excluded': false,
    'shear_planes': '1',
    'lines': 2,
    'bolts_per_line': 3,
    'gauge': 70.0,
    'pitch': 70.0,
    'slip_critical': false,
    'surface': 'A',
    'deformation_considered': true,
    'gusset_thickness': 12.0,
    'gusset_material': 'A572-50',
    'edge_end': 40.0,
    'edge_side': 40.0,
    'unbraced_length': 150.0,
    'k_factor': 1.0,
    'brace_thickness': 10.0,
    'brace_material': 'A36',
    'brace_edge_end': 40.0,
    'support_thickness': 16.0,
    'weld': 8.0,
    'weld_length': 250.0,
    'weld_angle': 0.0,
    'fexx': fexxE70,
  },
  _ => {
    'compression': 500e3,
    'tension': 0.0,
    'shear': 0.0,
    'plate_b': 300.0,
    'plate_n': 400.0,
    'plate_thickness': 20.0,
    'pedestal_b': 500.0,
    'pedestal_n': 600.0,
    'fc': 28.0,
    'rods': 4,
    'rod_diameter': 24.0,
    'rod_grade': 'F1554-36',
    'shear_by_rods': true,
  },
};

/// Request body: saved inputs plus the design method, with the shear plane
/// choice sent as a number.
Map<String, dynamic> connectionRequest(
  Map<String, dynamic> inputs,
  String method,
) => {
  ...inputs,
  if (inputs['shear_planes'] != null)
    'shear_planes': int.parse('${inputs['shear_planes']}'),
  'method': method,
};

String connectionLabel(AppLocalizations t, String type) => switch (type) {
  'shear_tab' => t.connShearTab,
  'gusset' => t.connGusset,
  _ => t.connBasePlate,
};

String groupLabel(AppLocalizations t, String key) => switch (key) {
  'forces' => t.connForces,
  'bolts' => t.connBolts,
  'plates' => t.connPlates,
  'welds' => t.connWelds,
  'concrete' => t.connConcrete,
  _ => t.connRods,
};

String fieldLabel(AppLocalizations t, String key) => switch (key) {
  'shear' => t.cfShear,
  'tension' => t.cfTension,
  'compression' => t.cfCompression,
  'bolt' => t.cfBolt,
  'bolt_group' => t.cfBoltGroup,
  'threads_excluded' => t.cfThreadsExcluded,
  'bolts' => t.cfBoltsInLine,
  'pitch' => t.cfPitch,
  'gauge' => t.cfGauge,
  'lines' => t.cfLines,
  'bolts_per_line' => t.cfBoltsPerLine,
  'shear_planes' => t.cfShearPlanes,
  'slip_critical' => t.cfSlipCritical,
  'surface' => t.cfSurface,
  'deformation_considered' => t.cfDeformation,
  'plate_thickness' => t.cfPlateThickness,
  'plate_material' => t.cfPlateMaterial,
  'edge_vertical' => t.cfEdgeVertical,
  'edge_plate' => t.cfEdgePlate,
  'weld_to_bolts' => t.cfWeldToBolts,
  'beam_web' => t.cfBeamWeb,
  'beam_material' => t.cfBeamMaterial,
  'edge_beam' => t.cfEdgeBeam,
  'support_thickness' => t.cfSupportThickness,
  'gusset_thickness' => t.cfGussetThickness,
  'gusset_material' => t.cfGussetMaterial,
  'edge_end' => t.cfEdgeEnd,
  'edge_side' => t.cfEdgeSide,
  'unbraced_length' => t.cfUnbracedLength,
  'k_factor' => t.cfKFactor,
  'brace_thickness' => t.cfBraceThickness,
  'brace_material' => t.cfBraceMaterial,
  'brace_edge_end' => t.cfBraceEdgeEnd,
  'weld' => t.cfWeld,
  'weld_length' => t.cfWeldLength,
  'weld_angle' => t.cfWeldAngle,
  'fexx' => t.cfFexx,
  'plate_b' => t.cfPlateB,
  'plate_n' => t.cfPlateN,
  'pedestal_b' => t.cfPedestalB,
  'pedestal_n' => t.cfPedestalN,
  'fc' => t.cfFc,
  'rods' => t.cfRods,
  'rod_diameter' => t.cfRodDiameter,
  'rod_grade' => t.cfRodGrade,
  'shear_by_rods' => t.cfShearByRods,
  _ => key,
};

String checkLabel(AppLocalizations t, String name, String fallback) =>
    switch (name) {
      'bolts' || 'bolt_group' => t.ccBolts,
      'slip' => t.ccSlip,
      'plate_shear_yielding' => t.ccPlateShearYielding,
      'plate_shear_rupture' => t.ccPlateShearRupture,
      'plate_block_shear' || 'gusset_block_shear' => t.ccBlockShear,
      'brace_block_shear' => t.ccBraceBlockShear,
      'plate_flexure' => t.ccPlateFlexYielding,
      'plate_flexural_rupture' => t.ccPlateFlexRupture,
      'gusset_tension_yielding' => t.ccTensionYielding,
      'gusset_tension_rupture' => t.ccTensionRupture,
      'gusset_compression' => t.ccCompression,
      'weld' => t.ccWeld,
      'concrete_bearing' => t.ccConcreteBearing,
      'rod_tension' => t.ccRodTension,
      'rod_shear' => t.ccRodShear,
      'rod_tension_with_shear' => t.ccRodCombined,
      _ => fallback,
    };
