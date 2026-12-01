import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import 'models.dart';

/// On-device copy of the projects last loaded from the engine, for offline
/// viewing. The server copy stays authoritative; nothing here is edited offline.
class LocalProjectStore {
  LocalProjectStore(this._prefs);

  static const _prefix = 'project.';
  final SharedPreferencesAsync _prefs;

  Future<void> put(ProjectEnvelope env) =>
      _prefs.setString('$_prefix${env.document.id}', jsonEncode(env.toJson()));

  Future<ProjectEnvelope?> get(String id) async {
    final raw = await _prefs.getString('$_prefix$id');
    return raw == null
        ? null
        : ProjectEnvelope.fromJson(jsonDecode(raw) as Map<String, dynamic>);
  }

  Future<List<ProjectEnvelope>> all() async {
    final keys = (await _prefs.getKeys()).where((k) => k.startsWith(_prefix));
    final items = <ProjectEnvelope>[];
    for (final key in keys) {
      final raw = await _prefs.getString(key);
      if (raw != null) {
        items.add(
          ProjectEnvelope.fromJson(jsonDecode(raw) as Map<String, dynamic>),
        );
      }
    }
    items.sort((a, b) => b.document.updatedAt.compareTo(a.document.updatedAt));
    return items;
  }
}
