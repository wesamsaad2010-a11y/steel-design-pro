import 'dart:convert';
import 'dart:typed_data';

import 'package:steel_design_pro/core/api_client.dart';
import 'package:steel_design_pro/data/models.dart';

Map<String, dynamic> sampleDocument({
  String id = '11111111-1111-4111-8111-111111111111',
  String name = 'Warehouse A',
  bool archived = false,
}) => {
  'schema_version': '1.0.0',
  'engine_version': '0.1.0',
  'project': {
    'id': id,
    'name': name,
    'location': 'Dammam',
    'client': '',
    'engineer': '',
    'building_type': 'warehouse',
    'risk_category': 'II',
    'revision': 'A',
    'description': '',
    'archived': archived,
    'created_at': '2026-12-01T10:00:00Z',
    'updated_at': '2026-12-01T10:00:00Z',
  },
  'codes': {'steel': 'AISC 360-22', 'loads': 'ASCE 7-22', 'method': 'LRFD'},
  'settings': {'units': 'SI', 'serviceability': {}, 'analysis': {}},
  'model': {
    'materials': [],
    'sections': [],
    'nodes': [],
    'members': [],
    'supports': [],
    'load_cases': [],
    'combinations': [],
  },
  'results': {'analysis': [], 'design': []},
  'outputs': {'drawings': [], 'reports': []},
};

ProjectEnvelope envelopeOf(Map<String, dynamic> doc, {int version = 1}) =>
    ProjectEnvelope(
      version: version,
      contentHash: 'x',
      document: ProjectDocument(doc),
    );

/// In-memory stand-in for the engine API used by widget tests.
class FakeApiClient implements ApiClient {
  FakeApiClient({this.online = true});

  bool online;
  final Map<String, ProjectEnvelope> store = {};
  int _seq = 0;
  NewProjectRequest? lastCreate;

  void _check() {
    if (!online) {
      throw ApiException('Cannot reach the engine server', offline: true);
    }
  }

  @override
  Future<EngineHealth> health() async {
    _check();
    return EngineHealth.fromJson({
      'engine_version': '0.1.0',
      'schema_version': '1.0.0',
      'supported_codes': [
        {'steel': 'AISC 360-22', 'loads': 'ASCE 7-22'},
      ],
      'modules': [
        {
          'key': 'projects',
          'name': 'Projects',
          'phase': 1,
          'status': 'AVAILABLE',
        },
        {
          'key': 'analysis',
          'name': 'Analysis',
          'phase': 4,
          'status': 'NOT_IMPLEMENTED',
        },
      ],
    });
  }

  @override
  Future<List<ProjectSummary>> listProjects({
    bool includeArchived = false,
  }) async {
    _check();
    return store.values
        .where((e) => includeArchived || !e.document.archived)
        .map(ProjectSummary.fromEnvelope)
        .toList();
  }

  @override
  Future<ProjectEnvelope> createProject(NewProjectRequest request) async {
    _check();
    lastCreate = request;
    final id =
        '22222222-2222-4222-8222-${(++_seq).toString().padLeft(12, '0')}';
    final doc = sampleDocument(id: id, name: request.name);
    (doc['codes'] as Map)['method'] = request.method;
    (doc['settings'] as Map)['units'] = request.units;
    final env = envelopeOf(doc);
    store[id] = env;
    return env;
  }

  @override
  Future<ProjectEnvelope> getProject(String id) async {
    _check();
    final env = store[id];
    if (env == null) throw ApiException('Project not found', statusCode: 404);
    return env;
  }

  @override
  Future<ProjectEnvelope> saveProject(
    ProjectDocument doc, {
    int? expectedVersion,
  }) async {
    _check();
    final current = store[doc.id]!;
    if (expectedVersion != null && expectedVersion != current.version) {
      throw ApiException('conflict', statusCode: 409);
    }
    return store[doc.id] = envelopeOf(doc.json, version: current.version + 1);
  }

  @override
  Future<ProjectEnvelope> duplicateProject(String id, {String? name}) async =>
      createProject(
        NewProjectRequest(name: name ?? '${store[id]!.document.name} (copy)'),
      );

  @override
  Future<ProjectEnvelope> setArchived(String id, bool archived) async {
    _check();
    final env = store[id]!;
    return store[id] = envelopeOf(
      env.document.withProjectInfo({'archived': archived}).json,
      version: env.version + 1,
    );
  }

  @override
  Future<Uint8List> exportProject(String id) async =>
      Uint8List.fromList(utf8.encode(jsonEncode(store[id]!.document.json)));

  @override
  Future<ProjectEnvelope> importProject(Uint8List fileBytes) async {
    _check();
    final env = envelopeOf(
      jsonDecode(utf8.decode(fileBytes)) as Map<String, dynamic>,
    );
    return store[env.document.id] = env;
  }
}
