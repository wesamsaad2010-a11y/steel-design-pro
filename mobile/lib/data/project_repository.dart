import 'dart:typed_data';

import '../core/api_client.dart';
import 'local_store.dart';
import 'models.dart';

/// Result of a list or load that may have come from the device cache.
class Loaded<T> {
  Loaded(this.value, {this.fromCache = false});
  final T value;
  final bool fromCache;
}

/// Projects come from the engine server; every successful load or save is
/// also cached on the device so the project list and details stay readable
/// when the server cannot be reached.
class ProjectRepository {
  ProjectRepository(this._api, this._cache);

  final ApiClient _api;
  final LocalProjectStore _cache;

  Future<Loaded<List<ProjectSummary>>> list({
    bool includeArchived = false,
  }) async {
    try {
      return Loaded(await _api.listProjects(includeArchived: includeArchived));
    } on ApiException catch (e) {
      if (!e.offline) rethrow;
      final cached = (await _cache.all())
          .where((env) => includeArchived || !env.document.archived)
          .map(ProjectSummary.fromEnvelope)
          .toList();
      return Loaded(cached, fromCache: true);
    }
  }

  Future<Loaded<ProjectEnvelope>> get(String id) async {
    try {
      return Loaded(await _remember(_api.getProject(id)));
    } on ApiException catch (e) {
      final cached = e.offline ? await _cache.get(id) : null;
      if (cached == null) rethrow;
      return Loaded(cached, fromCache: true);
    }
  }

  Future<ProjectEnvelope> create(NewProjectRequest request) =>
      _remember(_api.createProject(request));

  Future<ProjectEnvelope> save(
    ProjectDocument doc, {
    required int expectedVersion,
  }) => _remember(_api.saveProject(doc, expectedVersion: expectedVersion));

  Future<ProjectEnvelope> duplicate(String id, {String? name}) =>
      _remember(_api.duplicateProject(id, name: name));

  Future<ProjectEnvelope> setArchived(String id, bool archived) =>
      _remember(_api.setArchived(id, archived));

  Future<Uint8List> export(String id) => _api.exportProject(id);

  Future<ProjectEnvelope> import(Uint8List bytes) =>
      _remember(_api.importProject(bytes));

  Future<ProjectEnvelope> _remember(Future<ProjectEnvelope> call) async {
    final env = await call;
    await _cache.put(env);
    return env;
  }
}
