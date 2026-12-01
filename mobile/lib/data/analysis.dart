// Results of POST /api/v1/analysis/run (engine units: mm, N, N·mm, rad).
//
// Sign convention (docs/sign-conventions.md): N > 0 is tension; Vy, Vz, T
// act on the +x cut face; My > 0 puts the -z fibre in tension and Mz > 0 the
// -y fibre.

/// Station geometry of one member: distances from end i and local axes.
class MemberStations {
  MemberStations.fromJson(Map<String, dynamic> j)
    : member = j['member'] as int,
      length = (j['length'] as num).toDouble(),
      stations = _doubles(j['stations']),
      localAxes = [for (final row in j['local_axes'] as List) _doubles(row)];

  final int member;
  final double length;
  final List<double> stations;

  /// Rows: local x, y, z as unit vectors in global axes.
  final List<List<double>> localAxes;
}

class EquilibriumCheck {
  EquilibriumCheck.fromJson(Map<String, dynamic> j)
    : applied = _doubles(j['applied']),
      reactions = _doubles(j['reactions']),
      residualRatio = (j['residual_ratio'] as num).toDouble(),
      ok = j['ok'] as bool;

  final List<double> applied;
  final List<double> reactions;
  final double residualRatio;
  final bool ok;
}

/// Results of one load case or one load combination.
class ResultSet {
  ResultSet.fromJson(Map<String, dynamic> j)
    : id = j['id'] as String,
      name = j['name'] as String? ?? '',
      kind = j['kind'] as String,
      method = j['method'] as String?,
      factors = {
        for (final e in ((j['factors'] as Map?) ?? const {}).entries)
          e.key as String: (e.value as num).toDouble(),
      },
      displacements = {
        for (final row in j['displacements'] as List)
          ((row as List).first as num).round(): _doubles(row).sublist(1),
      },
      reactions = {
        for (final row in j['reactions'] as List)
          ((row as List).first as num).round(): _doubles(row).sublist(1),
      },
      forces = {
        for (final m in j['members'] as List)
          (m as Map)['member'] as int: [
            for (final row in m['forces'] as List) _doubles(row),
          ],
      },
      deflections = {
        for (final m in j['members'] as List)
          (m as Map)['member'] as int: [
            for (final row in m['deflection'] as List) _doubles(row),
          ],
      },
      equilibrium = EquilibriumCheck.fromJson(
        j['equilibrium'] as Map<String, dynamic>,
      ),
      maxNode = ((j['max_displacement'] as List)[0] as num).round(),
      maxDisplacement = ((j['max_displacement'] as List)[1] as num).toDouble(),
      secondOrder = j['second_order'] as bool? ?? false,
      iterations = j['iterations'] as int?,
      amplification = (j['amplification'] as num?)?.toDouble();

  final String id;
  final String name;
  final String kind; // case | combination
  final String? method;

  /// Load case id -> factor (combinations only).
  final Map<String, double> factors;

  /// Node id -> ux, uy, uz (mm), rx, ry, rz (rad).
  final Map<int, List<double>> displacements;

  /// Supported node id -> Fx, Fy, Fz (N), Mx, My, Mz (N·mm).
  final Map<int, List<double>> reactions;

  /// Member id -> per station N, Vy, Vz, T, My, Mz.
  final Map<int, List<List<double>>> forces;

  /// Member id -> per station local u, v, w (mm), total displacement.
  final Map<int, List<List<double>>> deflections;

  final EquilibriumCheck equilibrium;
  final int maxNode;
  final double maxDisplacement;
  final bool secondOrder;
  final int? iterations;
  final double? amplification;
}

class AnalysisResults {
  AnalysisResults.fromJson(Map<String, dynamic> j)
    : analysis = j['analysis'] as String,
      label = j['label'] as String,
      status = j['status'] as String,
      warnings = (j['warnings'] as List).cast<String>(),
      members = {
        for (final m in j['members'] as List)
          (m as Map)['member'] as int: MemberStations.fromJson(
            m as Map<String, dynamic>,
          ),
      },
      cases = [
        for (final c in j['cases'] as List)
          ResultSet.fromJson(c as Map<String, dynamic>),
      ],
      combinations = [
        for (final c in j['combinations'] as List)
          ResultSet.fromJson(c as Map<String, dynamic>),
      ];

  final String analysis; // first_order_linear | second_order_elastic
  final String label;
  final String status; // VALIDATED | NOT_VALIDATED
  final List<String> warnings;
  final Map<int, MemberStations> members;
  final List<ResultSet> cases;
  final List<ResultSet> combinations;

  bool get secondOrder => analysis == 'second_order_elastic';
  bool get validated => status == 'VALIDATED';
  List<ResultSet> get all => [...combinations, ...cases];
}

/// What the model view draws for a result set.
enum ResultMode {
  deformed(null),
  axial(0),
  shearY(1),
  shearZ(2),
  torsion(3),
  momentY(4),
  momentZ(5);

  const ResultMode(this.column);

  /// Column in the member force rows, or null for the deformed shape.
  final int? column;

  bool get isMoment => this == momentY || this == momentZ || this == torsion;
  bool get isShear => this == shearY || this == shearZ;
}

List<double> _doubles(Object? v) => [
  for (final x in v as List) (x as num).toDouble(),
];
