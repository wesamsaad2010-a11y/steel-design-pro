// Client-side views of the structural model (project `model` block) and of
// the Phase 2 modelling API. Raw JSON is kept where the engine owns the
// format, so that saving never drops fields this app does not know about.

/// Node coordinates in millimetres (engine units).
class ModelNode {
  const ModelNode(this.id, this.x, this.y, this.z);

  factory ModelNode.fromJson(Map<String, dynamic> j) => ModelNode(
    j['id'] as int,
    (j['x'] as num).toDouble(),
    (j['y'] as num).toDouble(),
    (j['z'] as num).toDouble(),
  );

  final int id;
  final double x;
  final double y;
  final double z;
}

class ModelMember {
  const ModelMember({
    required this.id,
    required this.nodeI,
    required this.nodeJ,
    required this.role,
    this.section,
    this.material,
    this.element = 'frame',
    this.group = '',
  });

  factory ModelMember.fromJson(Map<String, dynamic> j) => ModelMember(
    id: j['id'] as int,
    nodeI: j['node_i'] as int,
    nodeJ: j['node_j'] as int,
    role: j['role'] as String? ?? 'other',
    section: j['section'] as String?,
    material: j['material'] as String?,
    element: j['element'] as String? ?? 'frame',
    group: j['group'] as String? ?? '',
  );

  final int id;
  final int nodeI;
  final int nodeJ;
  final String role;
  final String? section;
  final String? material;
  final String element;
  final String group;
}

class ModelSupport {
  const ModelSupport(this.node, this.fixity);

  factory ModelSupport.fromJson(Map<String, dynamic> j) {
    final t = ['ux', 'uy', 'uz'].every((k) => j[k] as bool? ?? true);
    final r = ['rx', 'ry', 'rz'].map((k) => j[k] as bool? ?? false).toList();
    final fixity = t && r.every((v) => v)
        ? 'fixed'
        : t && r.every((v) => !v)
        ? 'pinned'
        : 'custom';
    return ModelSupport(j['node'] as int, fixity);
  }

  final int node;
  final String fixity; // fixed | pinned | custom
}

/// The structural model of a project, read from the document's `model` map.
class StructuralModel {
  StructuralModel(this.json)
    : plane = json['plane'] as String? ?? '3D',
      nodes = _list(json, 'nodes', ModelNode.fromJson),
      members = _list(json, 'members', ModelMember.fromJson),
      supports = _list(json, 'supports', ModelSupport.fromJson),
      sections = (json['sections'] as List<dynamic>? ?? const [])
          .cast<Map<String, dynamic>>(),
      materials = (json['materials'] as List<dynamic>? ?? const [])
          .cast<Map<String, dynamic>>();

  static List<T> _list<T>(
    Map<String, dynamic> json,
    String key,
    T Function(Map<String, dynamic>) f,
  ) => (json[key] as List<dynamic>? ?? const [])
      .map((e) => f(e as Map<String, dynamic>))
      .toList();

  final Map<String, dynamic> json;
  final String plane;
  final List<ModelNode> nodes;
  final List<ModelMember> members;
  final List<ModelSupport> supports;
  final List<Map<String, dynamic>> sections;
  final List<Map<String, dynamic>> materials;

  bool get isEmpty => nodes.isEmpty && members.isEmpty;

  Map<String, dynamic>? get template =>
      json['template'] as Map<String, dynamic>?;

  /// Members per role, in a stable order.
  Map<String, int> get roleCounts {
    final out = <String, int>{};
    for (final m in members) {
      out[m.role] = (out[m.role] ?? 0) + 1;
    }
    return Map.fromEntries(
      memberRoles.where(out.containsKey).map((r) => MapEntry(r, out[r]!)),
    );
  }

  List<LoadCaseView> get loadCases =>
      (json['load_cases'] as List<dynamic>? ?? const [])
          .map((e) => LoadCaseView(e as Map<String, dynamic>))
          .toList();

  List<CombinationView> get combinations =>
      (json['combinations'] as List<dynamic>? ?? const [])
          .map((e) => CombinationView(e as Map<String, dynamic>))
          .toList();

  Map<String, dynamic>? sectionById(String? id) {
    for (final s in sections) {
      if (s['id'] == id) return s;
    }
    return null;
  }
}

/// Engine MemberRole values, in display order.
const memberRoles = <String>[
  'column',
  'rafter',
  'beam',
  'truss_chord',
  'truss_web',
  'brace',
  'eave_strut',
  'strut',
  'other',
];

/// Short human label for a section definition, e.g. "W18X35" or
/// "Built-up 600x200x10/8".
String sectionLabel(Map<String, dynamic> s) {
  String n(Object? v) {
    final d = (v as num).toDouble();
    return d == d.roundToDouble() ? d.toInt().toString() : d.toString();
  }

  return switch (s['kind']) {
    'aisc' || 'en' => s['designation'] as String,
    'built_up_i' =>
      (s['name'] as String?)?.isNotEmpty == true
          ? s['name'] as String
          : 'BU ${n(s['d'])}x${n(s['bf_top'])}x${n(s['tf_top'])}/${n(s['tw'])}',
    'cf_lipped_c' => 'C ${n(s['D'])}x${n(s['B'])}x${n(s['lip'])}x${n(s['t'])}',
    'cf_lipped_z' => 'Z ${n(s['D'])}x${n(s['B'])}x${n(s['lip'])}x${n(s['t'])}',
    _ => s['id'] as String? ?? '?',
  };
}

/// Section properties as returned by the engine (mm, kg/m).
class SectionProps {
  SectionProps(this.json);

  final Map<String, dynamic> json;

  String get designation => json['designation'] as String;
  String get shapeType => json['shape_type'] as String;
  String get source => json['source'] as String;
  bool get validated => json['validated'] as bool? ?? false;
  double? operator [](String key) => (json[key] as num?)?.toDouble();
}

class MaterialInfo {
  MaterialInfo(this.json);

  final Map<String, dynamic> json;

  String get id => json['id'] as String;
  String get name => json['name'] as String;
  String get standard => json['standard'] as String;
  double get fy => (json['Fy'] as num).toDouble();
  double get fu => (json['Fu'] as num).toDouble();
  String get source => json['source'] as String? ?? '';
}

class SectionFamily {
  SectionFamily({
    required this.key,
    required this.name,
    required this.source,
    required this.available,
    this.note = '',
  });

  factory SectionFamily.fromJson(Map<String, dynamic> j) => SectionFamily(
    key: j['key'] as String,
    name: j['name'] as String,
    source: j['source'] as String,
    available: j['available'] as bool,
    note: j['note'] as String? ?? '',
  );

  final String key;
  final String name;
  final String source; // aisc | en | calculated
  final bool available;
  final String note;
}

class ModelIssue {
  ModelIssue(this.severity, this.code, this.message);

  factory ModelIssue.fromJson(Map<String, dynamic> j) => ModelIssue(
    j['severity'] as String,
    j['code'] as String,
    j['message'] as String,
  );

  final String severity; // error | warning
  final String code;
  final String message;

  bool get isError => severity == 'error';
}

class TemplateResult {
  TemplateResult(this.model, this.summary, this.issues);

  factory TemplateResult.fromJson(Map<String, dynamic> j) {
    final model = j['model'] as Map<String, dynamic>;
    return TemplateResult(
      model,
      (model['summary'] as Map<String, dynamic>? ?? const {}),
      (j['issues'] as List<dynamic>)
          .map((e) => ModelIssue.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }

  /// Generated plane, nodes, members and supports (engine JSON).
  final Map<String, dynamic> model;
  final Map<String, dynamic> summary;
  final List<ModelIssue> issues;
}

/// Template names accepted by POST /templates/{name}.
const templateNames = <String>['frame-building', 'canopy', 'truss'];

/// Load case as stored in the project (engine JSON), with typed getters.
class LoadCaseView {
  LoadCaseView(this.json);

  final Map<String, dynamic> json;

  String get id => json['id'] as String;
  String get name => json['name'] as String? ?? '';
  String get type => json['type'] as String;
  String get status => json['status'] as String? ?? 'VALIDATED';
  bool get validated => status == 'VALIDATED';
  List<String> get notes =>
      (json['notes'] as List<dynamic>? ?? const []).cast<String>();
  List<Map<String, dynamic>> get memberLoads =>
      (json['member_loads'] as List<dynamic>? ?? const [])
          .cast<Map<String, dynamic>>();
  List<Map<String, dynamic>> get nodalLoads =>
      (json['nodal_loads'] as List<dynamic>? ?? const [])
          .cast<Map<String, dynamic>>();
  Map<String, dynamic>? get generatedBy =>
      json['generated_by'] as Map<String, dynamic>?;
}

class CombinationView {
  CombinationView(this.json);

  final Map<String, dynamic> json;

  String get id => json['id'] as String;
  String get name => json['name'] as String? ?? '';
  String get method => json['method'] as String;
  String get clause => json['clause'] as String? ?? '';
  bool get validated =>
      (json['status'] as String? ?? 'VALIDATED') == 'VALIDATED';
}

/// ASCE 7-22 load types used by the engine (LoadType values).
const loadTypes = <String>['D', 'L', 'Lr', 'S', 'R', 'W', 'E'];
