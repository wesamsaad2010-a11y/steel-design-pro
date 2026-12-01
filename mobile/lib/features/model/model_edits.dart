// Pure edits of the project `model` map. Kept free of Flutter so they are
// unit-tested directly. The engine validates the result when it is saved.

import 'dart:convert';

import '../../data/structural.dart';

Map<String, dynamic> _copy(Map<String, dynamic> m) =>
    jsonDecode(jsonEncode(m)) as Map<String, dynamic>;

/// Replaces the geometry (plane, nodes, members, supports) with a generated
/// template and records the template parameters. Section and material
/// definitions already in the project are kept.
Map<String, dynamic> applyTemplate(
  Map<String, dynamic> model,
  String templateName,
  Map<String, dynamic> params,
  TemplateResult result,
) {
  final out = _copy(model);
  out['plane'] = result.model['plane'];
  out['nodes'] = result.model['nodes'];
  out['members'] = result.model['members'];
  out['supports'] = result.model['supports'];
  out['template'] = {
    'name': templateName.replaceAll('-', '_'),
    'params': params,
  };
  out.putIfAbsent('sections', () => <dynamic>[]);
  out.putIfAbsent('materials', () => <dynamic>[]);
  // design inputs refer to the old member ids
  out['member_design'] = <dynamic>[];
  return _copy(out);
}

bool _sameSection(Map<String, dynamic> a, Map<String, dynamic> b) {
  final x = Map.of(a)..remove('id');
  final y = Map.of(b)..remove('id');
  return jsonEncode(
        Map.fromEntries(
          x.entries.toList()..sort((p, q) => p.key.compareTo(q.key)),
        ),
      ) ==
      jsonEncode(
        Map.fromEntries(
          y.entries.toList()..sort((p, q) => p.key.compareTo(q.key)),
        ),
      );
}

/// Assigns [section] (a section definition without an id, or null to leave
/// sections unchanged) and/or [materialId] to every member with [role].
/// An identical section definition already in the project is reused;
/// otherwise the definition is added with a new id S1, S2, ...
Map<String, dynamic> assignRole(
  Map<String, dynamic> model,
  String role, {
  Map<String, dynamic>? section,
  String? materialId,
}) {
  final out = _copy(model);
  final sections = (out['sections'] as List<dynamic>? ?? <dynamic>[])
      .cast<Map<String, dynamic>>();
  String? sectionId;
  if (section != null) {
    for (final s in sections) {
      if (_sameSection(s, section)) sectionId = s['id'] as String;
    }
    if (sectionId == null) {
      final used = sections.map((s) => s['id']).toSet();
      var n = 1;
      while (used.contains('S$n')) {
        n++;
      }
      sectionId = 'S$n';
      sections.add({...section, 'id': sectionId});
    }
  }
  out['sections'] = sections;
  for (final m
      in (out['members'] as List<dynamic>? ?? const [])
          .cast<Map<String, dynamic>>()) {
    if (m['role'] != role) continue;
    if (sectionId != null) m['section'] = sectionId;
    if (materialId != null) m['material'] = materialId;
  }
  return out;
}

/// Section and material currently used by all members of [role], or null
/// when the members differ or have none.
(String?, String?) roleAssignment(StructuralModel model, String role) {
  final ms = model.members.where((m) => m.role == role).toList();
  if (ms.isEmpty) return (null, null);
  final s = ms.every((m) => m.section == ms.first.section)
      ? ms.first.section
      : null;
  final mat = ms.every((m) => m.material == ms.first.material)
      ? ms.first.material
      : null;
  return (s, mat);
}

/// Adds [loadCase] or replaces the case with the same id. Stored
/// combinations are cleared because they may no longer match the cases.
Map<String, dynamic> upsertLoadCase(
  Map<String, dynamic> model,
  Map<String, dynamic> loadCase,
) {
  final out = _copy(model);
  final cases =
      (out['load_cases'] as List<dynamic>? ?? <dynamic>[])
          .cast<Map<String, dynamic>>()
          .where((c) => c['id'] != loadCase['id'])
          .toList()
        ..add(_copy(loadCase));
  out['load_cases'] = cases;
  out['combinations'] = <dynamic>[];
  return out;
}

/// Replaces every case for which [replaced] is true, and any case with the
/// same id as a new one, by [loadCases]. Combinations are cleared.
Map<String, dynamic> replaceLoadCases(
  Map<String, dynamic> model,
  List<Map<String, dynamic>> loadCases,
  bool Function(Map<String, dynamic> loadCase) replaced,
) {
  final out = _copy(model);
  final ids = {for (final c in loadCases) c['id']};
  out['load_cases'] = [
    ...(out['load_cases'] as List<dynamic>? ?? <dynamic>[])
        .cast<Map<String, dynamic>>()
        .where((c) => !replaced(c) && !ids.contains(c['id'])),
    for (final c in loadCases) _copy(c),
  ];
  out['combinations'] = <dynamic>[];
  return out;
}

Map<String, dynamic> removeLoadCase(Map<String, dynamic> model, String id) {
  final out = _copy(model);
  out['load_cases'] = (out['load_cases'] as List<dynamic>? ?? <dynamic>[])
      .where((c) => (c as Map)['id'] != id)
      .toList();
  out['combinations'] = <dynamic>[];
  return out;
}

Map<String, dynamic> setCombinations(
  Map<String, dynamic> model,
  List<Map<String, dynamic>> combos,
) {
  final out = _copy(model);
  out['combinations'] = jsonDecode(jsonEncode(combos));
  return out;
}

/// Design length keys of a `member_design` entry (mm; absent = member length).
const designLengthKeys = ['lc_major', 'lc_minor', 'lb_pos', 'lb_neg'];

/// Sets the design lengths (mm, null = member length) of every member with
/// [role]. Entries without any length are removed.
Map<String, dynamic> setRoleDesignLengths(
  Map<String, dynamic> model,
  String role,
  Map<String, double?> lengths,
) {
  final out = _copy(model);
  final ids = {
    for (final m in (out['members'] as List? ?? const []).cast<Map>())
      if (m['role'] == role) m['id'] as int,
  };
  final entries = [
    for (final e in (out['member_design'] as List? ?? const []).cast<Map>())
      if (!ids.contains(e['member'])) e,
  ];
  final values = {
    for (final k in designLengthKeys)
      if (lengths[k] != null) k: lengths[k],
  };
  if (values.isNotEmpty) {
    for (final id in ids.toList()..sort()) {
      entries.add({'member': id, ...values});
    }
  }
  out['member_design'] = entries;
  return out;
}

/// Design lengths shared by all members of [role] (null where they differ
/// or are not set).
Map<String, double?> roleDesignLengths(
  Map<String, dynamic> model,
  String role,
) {
  final ids = [
    for (final m in (model['members'] as List? ?? const []).cast<Map>())
      if (m['role'] == role) m['id'] as int,
  ];
  final byId = {
    for (final e in (model['member_design'] as List? ?? const []).cast<Map>())
      e['member'] as int: e,
  };
  return {
    for (final k in designLengthKeys)
      k: () {
        final vs = ids.map((id) => (byId[id]?[k] as num?)?.toDouble()).toSet();
        return vs.length == 1 ? vs.first : null;
      }(),
  };
}
