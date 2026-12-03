// Results of /api/v1/connections (engine units: N, N·mm, mm, MPa).

class ConnectionCheck {
  ConnectionCheck.fromJson(Map<String, dynamic> j)
    : name = j['name'] as String,
      clause = j['clause'] as String,
      limitState = j['limit_state'] as String,
      demand = (j['demand'] as num).toDouble(),
      capacity = (j['capacity'] as num).toDouble(),
      ratio = (j['ratio'] as num).toDouble(),
      details = {
        for (final e in (j['details'] as Map? ?? const {}).entries)
          e.key as String: (e.value as num).toDouble(),
      };

  final String name;
  final String clause;
  final String limitState;
  final double demand;
  final double capacity;
  final double ratio;
  final Map<String, double> details;
}

class ConnectionResult {
  ConnectionResult.fromJson(Map<String, dynamic> j)
    : connection = j['connection'] as String,
      status = j['status'] as String,
      label = j['label'] as String,
      ratio = (j['ratio'] as num?)?.toDouble(),
      governing = j['governing'] as String?,
      checks = [
        for (final c in j['checks'] as List)
          ConnectionCheck.fromJson(c as Map<String, dynamic>),
      ],
      notChecked = (j['not_checked'] as List).cast<String>(),
      warnings = (j['warnings'] as List).cast<String>(),
      notes = (j['notes'] as List).cast<String>();

  /// shear_tab | gusset | base_plate
  final String connection;

  /// PASS | FAIL | INCOMPLETE (a required limit state is not implemented)
  final String status;
  final String label;
  final double? ratio;
  final String? governing;
  final List<ConnectionCheck> checks;
  final List<String> notChecked;
  final List<String> warnings;
  final List<String> notes;
}
