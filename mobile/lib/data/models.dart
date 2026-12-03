// Client-side models for the Steel Design Pro API.
//
// The project document is kept as the raw JSON map returned by the engine so
// that every field round-trips unchanged, including fields this app version
// does not know about yet. Typed getters read the parts the UI needs. The
// engine (Python) is the only place that validates a document.

import 'dart:convert';

import 'structural.dart';

class ProjectDocument {
  ProjectDocument(Map<String, dynamic> json)
    : json = Map.unmodifiable(jsonDecode(jsonEncode(json)) as Map);

  final Map<String, dynamic> json;

  Map<String, dynamic> get _project => json['project'] as Map<String, dynamic>;
  Map<String, dynamic> get _codes => json['codes'] as Map<String, dynamic>;
  Map<String, dynamic> get _settings =>
      json['settings'] as Map<String, dynamic>;

  String get schemaVersion => json['schema_version'] as String;
  String get id => _project['id'] as String;
  String get name => _project['name'] as String;
  String get location => _project['location'] as String? ?? '';
  String get client => _project['client'] as String? ?? '';
  String get engineer => _project['engineer'] as String? ?? '';
  String get description => _project['description'] as String? ?? '';
  String get buildingType => _project['building_type'] as String;
  String get riskCategory => _project['risk_category'] as String;
  String get revision => _project['revision'] as String;
  bool get archived => _project['archived'] as bool? ?? false;
  DateTime get updatedAt => DateTime.parse(_project['updated_at'] as String);
  String get steelCode => _codes['steel'] as String;
  String get loadCode => _codes['loads'] as String;
  String get method => _codes['method'] as String;
  String get units => _settings['units'] as String;

  /// Serviceability limits (project criteria), e.g. vertical_ratio.
  Map<String, dynamic> get serviceability =>
      (_settings['serviceability'] as Map<String, dynamic>?) ?? const {};

  /// Saved purlin and girt inputs: {"roof": {...}, "wall": {...}}.
  Map<String, dynamic> get purlins =>
      (_settings['purlins'] as Map<String, dynamic>?) ?? const {};

  /// Returns a copy with the given `project` info fields replaced.
  ProjectDocument withProjectInfo(Map<String, dynamic> changes) {
    final copy = jsonDecode(jsonEncode(json)) as Map<String, dynamic>;
    (copy['project'] as Map<String, dynamic>).addAll(changes);
    return ProjectDocument(copy);
  }

  ProjectDocument withCodes({String? method}) {
    final copy = jsonDecode(jsonEncode(json)) as Map<String, dynamic>;
    if (method != null) {
      (copy['codes'] as Map<String, dynamic>)['method'] = method;
    }
    return ProjectDocument(copy);
  }

  StructuralModel get model =>
      StructuralModel(json['model'] as Map<String, dynamic>? ?? const {});

  /// Returns a copy whose `model` map is replaced by [model].
  ProjectDocument withModel(Map<String, dynamic> model) {
    final copy = jsonDecode(jsonEncode(json)) as Map<String, dynamic>;
    copy['model'] = jsonDecode(jsonEncode(model));
    return ProjectDocument(copy);
  }

  /// Saved connection inputs by type: shear_tab, gusset, base_plate.
  Map<String, dynamic> get connections =>
      (_settings['connections'] as Map<String, dynamic>?) ?? const {};

  /// Returns a copy with the inputs of connection [type] replaced.
  ProjectDocument withConnection(String type, Map<String, dynamic> inputs) {
    final copy = jsonDecode(jsonEncode(json)) as Map<String, dynamic>;
    final settings = copy['settings'] as Map<String, dynamic>;
    final all = (settings['connections'] as Map<String, dynamic>?) ?? {};
    all[type] = jsonDecode(jsonEncode(inputs));
    settings['connections'] = all;
    return ProjectDocument(copy);
  }

  /// Returns a copy with the purlin inputs of [surface] replaced.
  ProjectDocument withPurlins(String surface, Map<String, dynamic> inputs) {
    final copy = jsonDecode(jsonEncode(json)) as Map<String, dynamic>;
    final settings = copy['settings'] as Map<String, dynamic>;
    final all = (settings['purlins'] as Map<String, dynamic>?) ?? {};
    all[surface] = jsonDecode(jsonEncode(inputs));
    settings['purlins'] = all;
    return ProjectDocument(copy);
  }

  ProjectDocument withServiceability(Map<String, dynamic> limits) {
    final copy = jsonDecode(jsonEncode(json)) as Map<String, dynamic>;
    (copy['settings'] as Map<String, dynamic>)['serviceability'] = jsonDecode(
      jsonEncode(limits),
    );
    return ProjectDocument(copy);
  }

  ProjectDocument withUnits(String units) {
    final copy = jsonDecode(jsonEncode(json)) as Map<String, dynamic>;
    (copy['settings'] as Map<String, dynamic>)['units'] = units;
    return ProjectDocument(copy);
  }
}

class ProjectEnvelope {
  ProjectEnvelope({
    required this.version,
    required this.contentHash,
    required this.document,
    this.migrationsApplied = const [],
  });

  factory ProjectEnvelope.fromJson(Map<String, dynamic> json) =>
      ProjectEnvelope(
        version: json['version'] as int,
        contentHash: json['content_hash'] as String,
        migrationsApplied:
            (json['migrations_applied'] as List<dynamic>? ?? const [])
                .cast<String>(),
        document: ProjectDocument(json['document'] as Map<String, dynamic>),
      );

  final int version;
  final String contentHash;
  final List<String> migrationsApplied;
  final ProjectDocument document;

  Map<String, dynamic> toJson() => {
    'version': version,
    'content_hash': contentHash,
    'migrations_applied': migrationsApplied,
    'document': document.json,
  };
}

class ProjectSummary {
  ProjectSummary({
    required this.id,
    required this.name,
    required this.buildingType,
    required this.archived,
    required this.version,
    required this.updatedAt,
  });

  factory ProjectSummary.fromJson(Map<String, dynamic> json) => ProjectSummary(
    id: json['id'] as String,
    name: json['name'] as String,
    buildingType: json['building_type'] as String,
    archived: json['archived'] as bool,
    version: json['version'] as int,
    updatedAt: DateTime.parse(json['updated_at'] as String),
  );

  factory ProjectSummary.fromEnvelope(ProjectEnvelope env) => ProjectSummary(
    id: env.document.id,
    name: env.document.name,
    buildingType: env.document.buildingType,
    archived: env.document.archived,
    version: env.version,
    updatedAt: env.document.updatedAt,
  );

  final String id;
  final String name;
  final String buildingType;
  final bool archived;
  final int version;
  final DateTime updatedAt;
}

class EngineModuleInfo {
  EngineModuleInfo({
    required this.key,
    required this.name,
    required this.phase,
    required this.status,
  });

  factory EngineModuleInfo.fromJson(Map<String, dynamic> json) =>
      EngineModuleInfo(
        key: json['key'] as String,
        name: json['name'] as String,
        phase: json['phase'] as int,
        status: json['status'] as String,
      );

  final String key;
  final String name;
  final int phase;
  final String status;

  bool get available => status == 'AVAILABLE';
}

class EngineHealth {
  EngineHealth({
    required this.engineVersion,
    required this.schemaVersion,
    required this.codeSets,
    required this.modules,
  });

  factory EngineHealth.fromJson(Map<String, dynamic> json) => EngineHealth(
    engineVersion: json['engine_version'] as String,
    schemaVersion: json['schema_version'] as String,
    codeSets: (json['supported_codes'] as List<dynamic>)
        .map((e) => '${e['steel']} + ${e['loads']}')
        .toList(),
    modules: (json['modules'] as List<dynamic>)
        .map((e) => EngineModuleInfo.fromJson(e as Map<String, dynamic>))
        .toList(),
  );

  final String engineVersion;
  final String schemaVersion;
  final List<String> codeSets;
  final List<EngineModuleInfo> modules;
}

/// Values for a new project, sent to POST /projects.
class NewProjectRequest {
  NewProjectRequest({
    required this.name,
    this.location = '',
    this.client = '',
    this.engineer = '',
    this.description = '',
    this.buildingType = 'pemb',
    this.riskCategory = 'II',
    this.method = 'LRFD',
    this.units = 'SI',
  });

  final String name;
  final String location;
  final String client;
  final String engineer;
  final String description;
  final String buildingType;
  final String riskCategory;
  final String method;
  final String units;

  Map<String, dynamic> toJson() => {
    'name': name,
    'location': location,
    'client': client,
    'engineer': engineer,
    'description': description,
    'building_type': buildingType,
    'risk_category': riskCategory,
    'method': method,
    'units': units,
  };
}
