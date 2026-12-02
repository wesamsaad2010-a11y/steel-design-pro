// Results of /api/v1/coldformed (engine units: N, N·mm, mm, kPa).

double _d(Object? v) => (v as num).toDouble();

Map<String, double> _map(Object? j) => {
  for (final e in (j as Map? ?? const {}).entries)
    e.key as String: (e.value as num).toDouble(),
};

/// One zone of ASCE 7-22 Chapter 30 pressures; [pIn] toward the surface
/// (positive) and [pOut] away from it (negative), kPa.
class CCZone {
  CCZone.fromJson(Map<String, dynamic> j)
    : zone = j['zone'] as String,
      gcpPos = _d(j['gcp_pos']),
      gcpNeg = _d(j['gcp_neg']),
      pIn = _d(j['p_in']),
      pOut = _d(j['p_out']);

  final String zone;
  final double gcpPos;
  final double gcpNeg;
  final double pIn;
  final double pOut;
}

class CCPressures {
  CCPressures.fromJson(Map<String, dynamic> j)
    : figure = j['figure'] as String,
      qh = _d(j['qh_kpa']),
      areaM2 = _d(j['area_m2']),
      gcpi = _d(j['gcpi']),
      zones = [
        for (final z in j['zones'] as List)
          CCZone.fromJson(z as Map<String, dynamic>),
      ],
      notes = (j['notes'] as List).cast<String>();

  final String figure;
  final double qh;
  final double areaM2;
  final double gcpi;
  final List<CCZone> zones;
  final List<String> notes;
}

class PurlinCheck {
  PurlinCheck.fromJson(Map<String, dynamic> j)
    : name = j['name'] as String,
      clause = j['clause'] as String,
      combination = j['combination'] as String,
      demand = _d(j['demand']),
      capacity = _d(j['capacity']),
      ratio = _d(j['ratio']),
      x = _d(j['x']),
      details = _map(j['details']);

  /// flexure_in, flexure_out, shear, bending_shear or deflection.
  final String name;
  final String clause;
  final String combination;
  final double demand;
  final double capacity;
  final double ratio;
  final double x;
  final Map<String, double> details;

  bool get isMoment => name.startsWith('flexure');
}

class PurlinResult {
  PurlinResult.fromJson(Map<String, dynamic> j)
    : status = j['status'] as String,
      label = j['label'] as String,
      ratio = (j['ratio'] as num?)?.toDouble(),
      governing = j['governing'] as String?,
      checks = [
        for (final c in j['checks'] as List)
          PurlinCheck.fromJson(c as Map<String, dynamic>),
      ],
      deflections = [
        for (final c in j['deflections'] as List)
          PurlinCheck.fromJson(c as Map<String, dynamic>),
      ],
      buckling = _map(j['buckling']),
      combinations = [
        for (final c in j['combinations'] as List)
          '${(c as Map)['id']}: ${c['name']}',
      ],
      warnings = (j['warnings'] as List).cast<String>(),
      notes = (j['notes'] as List).cast<String>();

  /// PASS | FAIL | NOT_APPLICABLE
  final String status;
  final String label;
  final double? ratio;
  final String? governing;
  final List<PurlinCheck> checks;
  final List<PurlinCheck> deflections;
  final Map<String, double> buckling;
  final List<String> combinations;
  final List<String> warnings;
  final List<String> notes;
}
