// Results of POST /api/v1/design/run (engine units: N, N·mm, mm).

class DesignCheck {
  DesignCheck.fromJson(Map<String, dynamic> j)
    : name = j['name'] as String,
      clause = j['clause'] as String,
      limitState = j['limit_state'] as String,
      ratio = (j['ratio'] as num).toDouble(),
      demand = (j['demand'] as num).toDouble(),
      capacity = (j['capacity'] as num).toDouble(),
      combination = j['combination'] as String,
      x = (j['x'] as num).toDouble(),
      details = {
        for (final e in (j['details'] as Map? ?? const {}).entries)
          e.key as String: (e.value as num).toDouble(),
      },
      notes = (j['notes'] as List? ?? const []).cast<String>();

  /// tension, compression, flexure_major, flexure_minor, shear_major,
  /// shear_minor or combined.
  final String name;
  final String clause;
  final String limitState;
  final double ratio;
  final double demand;
  final double capacity;
  final String combination;
  final double x;
  final Map<String, double> details;
  final List<String> notes;

  bool get isMoment => name.startsWith('flexure');
  bool get isCombined => name == 'combined';
}

class MemberDesign {
  MemberDesign.fromJson(Map<String, dynamic> j)
    : member = j['member'] as int,
      role = j['role'] as String,
      section = j['section'] as String,
      material = j['material'] as String,
      length = (j['length'] as num).toDouble(),
      status = j['status'] as String,
      ratio = (j['ratio'] as num?)?.toDouble(),
      governing = j['governing'] as String?,
      checks = [
        for (final c in j['checks'] as List)
          DesignCheck.fromJson(c as Map<String, dynamic>),
      ],
      lengths = {
        for (final e in (j['lengths'] as Map? ?? const {}).entries)
          e.key as String: (e.value as num).toDouble(),
      },
      notes = (j['notes'] as List? ?? const []).cast<String>();

  final int member;
  final String role;
  final String section;
  final String material;
  final double length;

  /// PASS | FAIL | NOT_IMPLEMENTED | ERROR
  final String status;
  final double? ratio;
  final String? governing;
  final List<DesignCheck> checks;
  final Map<String, double> lengths;
  final List<String> notes;
}

class DeflectionCheck {
  DeflectionCheck.fromJson(Map<String, dynamic> j)
    : member = j['member'] as int,
      kind = j['kind'] as String,
      loadCase = j['case'] as String,
      value = (j['value'] as num).toDouble(),
      limit = (j['limit'] as num).toDouble(),
      ratio = (j['ratio'] as num).toDouble(),
      status = j['status'] as String;

  final int member;
  final String kind; // vertical | drift
  final String loadCase;
  final double value;
  final double limit;
  final double ratio;
  final String status;
}

class DesignResults {
  DesignResults.fromJson(Map<String, dynamic> j)
    : method = j['method'] as String,
      label = j['label'] as String,
      status = j['status'] as String,
      warnings = (j['warnings'] as List).cast<String>(),
      variants = (j['variants'] as List).length,
      members = [
        for (final m in j['members'] as List)
          MemberDesign.fromJson(m as Map<String, dynamic>),
      ],
      serviceability = [
        for (final c in j['serviceability'] as List? ?? const [])
          DeflectionCheck.fromJson(c as Map<String, dynamic>),
      ];

  final String method;
  final String label;
  final String status;
  final List<String> warnings;

  /// Number of analyses run (combinations times notional load directions).
  final int variants;
  final List<MemberDesign> members;
  final List<DeflectionCheck> serviceability;

  bool get validated => status == 'VALIDATED';
  int count(String s) => members.where((m) => m.status == s).length;
}
