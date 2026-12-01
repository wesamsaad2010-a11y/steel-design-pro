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
