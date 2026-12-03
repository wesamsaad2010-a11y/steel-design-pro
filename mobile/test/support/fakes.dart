import 'dart:math' as math;
import 'dart:convert';
import 'dart:typed_data';

import 'package:steel_design_pro/core/api_client.dart';
import 'package:steel_design_pro/data/analysis.dart';
import 'package:steel_design_pro/data/coldformed.dart';
import 'package:steel_design_pro/data/connections.dart';
import 'package:steel_design_pro/data/design.dart';
import 'package:steel_design_pro/data/drawings.dart';
import 'package:steel_design_pro/data/models.dart';
import 'package:steel_design_pro/data/reports.dart';
import 'package:steel_design_pro/data/structural.dart';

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

  // ---------------------------------------------------------------- Phase 2
  // Test fixtures only: small, self-consistent responses in engine units.

  String? lastTemplate;
  Map<String, dynamic>? lastTemplateParams;
  final List<Map<String, dynamic>> checkedModels = [];

  static Map<String, dynamic> props(String designation, String type) => {
    'designation': designation,
    'shape_type': type,
    'source': 'Test catalogue',
    'validated': true,
    'A': 6650.0,
    'd': 450.0,
    'bf': 152.0,
    'tw': 7.62,
    'tf': 10.8,
    'Ix': 2.12e8,
    'Iy': 6.3e6,
    'Sx': 9.44e5,
    'Sy': 8.3e4,
    'Zx': 1.09e6,
    'Zy': 1.3e5,
    'rx': 179.0,
    'ry': 31.0,
    'J': 2.1e5,
    'Cw': 3.0e11,
    'weight_per_m': 52.0,
  };

  @override
  Future<List<MaterialInfo>> materials() async {
    _check();
    return [
      for (final (id, fy, fu) in [
        ('A992', 344.7, 448.2),
        ('S355', 355.0, 470.0),
      ])
        MaterialInfo({
          'id': id,
          'name': '$id test grade',
          'standard': id,
          'Fy': fy,
          'Fu': fu,
          'E': 199948.0,
          'G': 77221.0,
          'nu': 0.3,
          'density': 7849.0,
          'source': 'test',
        }),
    ];
  }

  @override
  Future<List<SectionFamily>> sectionFamilies() async {
    _check();
    return [
      SectionFamily(
        key: 'W',
        name: 'W shapes',
        source: 'aisc',
        available: true,
        note: 'AISC',
      ),
      SectionFamily(
        key: 'IPE',
        name: 'IPE (EN)',
        source: 'en',
        available: false,
        note: 'not imported',
      ),
      SectionFamily(
        key: 'BUILT_UP_I',
        name: 'Built-up',
        source: 'calculated',
        available: true,
      ),
      SectionFamily(
        key: 'CF_LIPPED_C',
        name: 'Cold-formed C',
        source: 'calculated',
        available: true,
      ),
    ];
  }

  @override
  Future<List<SectionProps>> searchSections(
    String source, {
    String? family,
    String query = '',
    int limit = 200,
  }) async {
    _check();
    return [
      for (final d in ['W18X35', 'W18X40', 'W21X44'])
        if (d.contains(query.toUpperCase()))
          SectionProps(props(d, family ?? 'W')),
    ];
  }

  @override
  Future<SectionProps> sectionProperties(Map<String, dynamic> section) async {
    _check();
    if (section['kind'] == 'aisc' || section['kind'] == 'en') {
      return SectionProps(props(section['designation'] as String, 'W'));
    }
    return SectionProps({
      ...props('Calculated', 'built_up_i'),
      'd': section['d'] ?? section['D'],
    });
  }

  @override
  Future<TemplateResult> generateTemplate(
    String name,
    Map<String, dynamic> params,
  ) async {
    _check();
    lastTemplate = name;
    lastTemplateParams = params;
    Map<String, dynamic> node(int id, double x, double z) => {
      'id': id,
      'x': x,
      'y': 0.0,
      'z': z,
    };
    Map<String, dynamic> member(int id, int i, int j, String role) => {
      'id': id,
      'node_i': i,
      'node_j': j,
      'role': role,
      'section': null,
      'material': params['material'] ?? 'A992',
      'element': 'frame',
    };
    return TemplateResult.fromJson({
      'model': {
        'plane': 'XZ',
        'nodes': [
          node(1, 0, 0),
          node(2, 0, 7000),
          node(3, 12000, 8200),
          node(4, 24000, 7000),
          node(5, 24000, 0),
        ],
        'members': [
          member(1, 1, 2, 'column'),
          member(2, 2, 3, 'rafter'),
          member(3, 3, 4, 'rafter'),
          member(4, 5, 4, 'column'),
        ],
        'supports': [
          {
            'node': 1,
            'ux': true,
            'uy': true,
            'uz': true,
            'rx': false,
            'ry': false,
            'rz': false,
          },
          {
            'node': 5,
            'ux': true,
            'uy': true,
            'uz': true,
            'rx': false,
            'ry': false,
            'rz': false,
          },
        ],
        'summary': {'frames': 1, 'eave_height_mm': 7000.0},
      },
      'issues': [
        for (var i = 1; i <= 4; i++)
          {
            'severity': 'warning',
            'code': 'section_unassigned',
            'message': 'Member $i has no section assigned',
          },
      ],
    });
  }

  @override
  Future<List<ModelIssue>> checkModel(Map<String, dynamic> model) async {
    _check();
    checkedModels.add(model);
    return [
      for (final m
          in (model['members'] as List<dynamic>? ?? const [])
              .cast<Map<String, dynamic>>())
        if (m['section'] == null)
          ModelIssue(
            'warning',
            'section_unassigned',
            'Member ${m['id']} has no section assigned',
          ),
    ];
  }

  // ---------------------------------------------------------------- Phase 3

  final List<(String, Map<String, dynamic>)> loadRequests = [];
  Map<String, dynamic>? lastCombinationRequest;

  @override
  Future<Map<String, dynamic>> generateLoadCase(
    String generator,
    Map<String, dynamic> body,
  ) async {
    _check();
    loadRequests.add((generator, body));
    final members = (body['model']['members'] as List)
        .cast<Map<String, dynamic>>();
    final id = body['case_id'] as String;
    return switch (generator) {
      'seismic-elf' => {
        'id': id,
        'type': 'E',
        'nodal_loads': [
          {'node': 2, 'fx': 5000.0},
          {'node': 4, 'fx': 5000.0},
        ],
        'member_loads': <dynamic>[],
        'generated_by': {
          'generator': 'seismic_elf',
          'V_N': 10000.0,
          'sds': body['sds'],
        },
        'status': 'NOT_VALIDATED',
        'notes': ['Cs = 0.1 (Eq. 12.8-3)'],
      },
      _ => {
        'id': id,
        'name': body['name'] ?? '',
        'type': generator == 'roof-live' ? 'Lr' : body['type'],
        'nodal_loads': <dynamic>[],
        'member_loads': [
          for (final m in members)
            if (m['role'] == 'rafter')
              {
                'member': m['id'],
                'direction': 'GZ',
                'w1': -1.0,
                'projected': generator == 'roof-live',
              },
        ],
        'self_weight': body['self_weight'] == true,
        'status': generator == 'roof-live' ? 'NOT_VALIDATED' : 'VALIDATED',
        'notes': <String>[],
      },
    };
  }

  @override
  Future<List<Map<String, dynamic>>> generateLoadCases(
    String generator,
    Map<String, dynamic> body,
  ) async {
    _check();
    loadRequests.add((generator, body));
    final members = (body['model']['members'] as List)
        .cast<Map<String, dynamic>>();
    final prefix = body['case_prefix'] as String;
    return [
      for (var k = 1; k <= 2; k++)
        {
          'id': '$prefix$k',
          'name': 'Wind LC1 ${k == 1 ? '+X' : '-X'}',
          'type': 'W',
          'nodal_loads': <dynamic>[],
          'member_loads': [
            for (final m in members)
              if (m['role'] == 'column')
                {'member': m['id'], 'direction': 'GX', 'w1': 1.0},
          ],
          'generated_by': {'generator': 'wind_low_rise', 'v_mps': body['v']},
          'status': 'NOT_VALIDATED',
          'notes': ['qh = 1.0 kPa'],
        },
    ];
  }

  @override
  Future<List<Map<String, dynamic>>> loadCombinations(
    Map<String, dynamic> body,
  ) async {
    _check();
    lastCombinationRequest = body;
    final cases = (body['load_cases'] as List).cast<Map<String, dynamic>>();
    final dead = [
      for (final c in cases)
        if (c['type'] == 'D') c['id'] as String,
    ];
    return [
      {
        'id': 'L1',
        'name': dead.map((d) => '1.4$d').join(' + '),
        'method': 'LRFD',
        'factors': {for (final d in dead) d: 1.4},
        'clause': 'ASCE 7-22 2.3.1 (1a)',
        'generated': true,
        'status': 'NOT_VALIDATED',
      },
    ];
  }

  // ---------------------------------------------------------------- Phase 4

  final List<(Map<String, dynamic>, bool)> analysisRequests = [];

  /// A small, self-consistent result: each member carries N = -10 kN,
  /// a parabolic My up to 20 kN·m and a 5 mm sway at mid-length.
  @override
  Future<AnalysisResults> runAnalysis(
    Map<String, dynamic> model, {
    bool secondOrder = false,
  }) async {
    _check();
    analysisRequests.add((model, secondOrder));
    final nodes = {
      for (final n in (model['nodes'] as List).cast<Map<String, dynamic>>())
        n['id'] as int: n,
    };
    final members = (model['members'] as List).cast<Map<String, dynamic>>();
    final supports = (model['supports'] as List).cast<Map<String, dynamic>>();
    double len(Map<String, dynamic> m) {
      final a = nodes[m['node_i']]!, b = nodes[m['node_j']]!;
      double d(String k) => (b[k] as num).toDouble() - (a[k] as num).toDouble();
      return math.sqrt(d('x') * d('x') + d('y') * d('y') + d('z') * d('z'));
    }

    Map<String, dynamic> set(String id, String kind, [Object? factors]) => {
      'id': id,
      'name': '',
      'kind': kind,
      'factors': factors,
      'displacements': [
        for (final n in nodes.keys) [n.toDouble(), 1.0, 0, -2.0, 0, 0.001, 0],
      ],
      'reactions': [
        for (final s in supports)
          [(s['node'] as int).toDouble(), 5e3, 0, 2e4, 0, 1e7, 0],
      ],
      'members': [
        for (final m in members)
          {
            'member': m['id'],
            'forces': [
              for (final f in [0.0, 0.5, 1.0])
                [-1e4, 0, 3e3, 0, 2e7 * 4 * f * (1 - f), 0],
            ],
            'deflection': [
              for (final f in [0.0, 0.5, 1.0]) [0, 0, 5.0 * 4 * f * (1 - f)],
            ],
          },
      ],
      'equilibrium': {
        'applied': [0, 0, -4e4, 0, 0, 0],
        'reactions': [0, 0, 4e4, 0, 0, 0],
        'residual_ratio': 1e-12,
        'ok': true,
      },
      'max_displacement': [nodes.keys.first.toDouble(), 5.0],
      'second_order': kind == 'combination' && secondOrder,
      'iterations': kind == 'combination' && secondOrder ? 3 : null,
      'amplification': kind == 'combination' && secondOrder ? 1.12 : null,
    };

    final cases = (model['load_cases'] as List).cast<Map<String, dynamic>>();
    final combos = (model['combinations'] as List).cast<Map<String, dynamic>>();
    return AnalysisResults.fromJson({
      'analysis': secondOrder ? 'second_order_elastic' : 'first_order_linear',
      'label': secondOrder
          ? 'Second-order elastic analysis (fake)'
          : 'First-order linear elastic analysis (fake)',
      'status': 'VALIDATED',
      'warnings': <String>[],
      'auto_restrained': <String>[],
      'members': [
        for (final m in members)
          {
            'member': m['id'],
            'length': len(m),
            'stations': [0.0, len(m) / 2, len(m)],
            'local_axes': [
              [1.0, 0.0, 0.0],
              [0.0, 1.0, 0.0],
              [0.0, 0.0, 1.0],
            ],
          },
      ],
      'cases': [for (final c in cases) set(c['id'] as String, 'case')],
      'combinations': [
        for (final c in combos)
          set(c['id'] as String, 'combination', c['factors']),
      ],
    });
  }

  final List<(Map<String, dynamic>, String, Map<String, dynamic>)>
  designRequests = [];

  /// Member 1 fails in flexure (ratio 1.25), the others pass at 0.5.
  @override
  Future<DesignResults> runDesign(
    Map<String, dynamic> model, {
    required String method,
    Map<String, dynamic> limits = const {},
  }) async {
    _check();
    designRequests.add((model, method, limits));
    final members = (model['members'] as List).cast<Map<String, dynamic>>();
    Map<String, dynamic> check(String name, double ratio) => {
      'name': name,
      'clause': name == 'flexure_major' ? 'F2' : 'H1-1a',
      'limit_state': name == 'flexure_major'
          ? 'lateral-torsional buckling'
          : 'combined',
      'ratio': ratio,
      'demand': ratio * 1e8,
      'capacity': 1e8,
      'combination': 'C1 N+X',
      'x': 1000.0,
      'details': {'Cb': 1.14},
      'notes': <String>[],
    };
    return DesignResults.fromJson({
      'method': method,
      'label': 'Direct Analysis Method (fake)',
      'status': 'NOT_VALIDATED',
      'warnings': ['AISC 360-22 equations not yet verified (fake)'],
      'variants': [
        {'id': 'C1 N+X'},
        {'id': 'C1 N-X'},
      ],
      'members': [
        for (final m in members)
          {
            'member': m['id'],
            'role': m['role'] ?? 'other',
            'section': m['section'] ?? '',
            'material': m['material'] ?? '',
            'length': 6000.0,
            'status': m['id'] == 1 ? 'FAIL' : 'PASS',
            'ratio': m['id'] == 1 ? 1.25 : 0.5,
            'governing': 'flexure_major',
            'checks': [
              check('flexure_major', m['id'] == 1 ? 1.25 : 0.5),
              check('combined', m['id'] == 1 ? 1.1 : 0.4),
            ],
            'lengths': {'Lb+z': 6000.0},
            'notes': <String>[],
          },
      ],
      'serviceability': [
        {
          'member': members.first['id'],
          'kind': 'vertical',
          'case': 'L',
          'value': 12.0,
          'limit': 33.3,
          'ratio': 0.36,
          'status': 'PASS',
        },
      ],
    });
  }

  final windCCRequests = <Map<String, dynamic>>[];
  final purlinRequests = <Map<String, dynamic>>[];

  @override
  Future<CCPressures> windCC(Map<String, dynamic> body) async {
    _check();
    windCCRequests.add(body);
    final wall = body['surface'] == 'wall';
    return CCPressures.fromJson({
      'figure': wall ? 'Figure 30.3-1' : 'Figure 30.3-2A',
      'qh_kpa': 1.15,
      'area_m2': 12.0,
      'gcpi': 0.18,
      'zones': [
        for (final (z, neg)
            in wall
                ? [('4', -0.9), ('5', -1.1)]
                : [('1', -1.4), ('2', -1.85), ('3', -2.0)])
          {
            'zone': z,
            'gcp_pos': 0.2,
            'gcp_neg': neg,
            'p_in': 0.77,
            'p_out': 0.98 * (neg - 0.18),
          },
      ],
      'notes': ['Eq. 30.3-1 (fake)'],
    });
  }

  @override
  Future<PurlinResult> designPurlin(Map<String, dynamic> body) async {
    _check();
    purlinRequests.add(body);
    Map<String, dynamic> check(String name, double ratio, String clause) => {
      'name': name,
      'clause': clause,
      'combination': 'L3',
      'demand': ratio * 1e7,
      'capacity': 1e7,
      'ratio': ratio,
      'x': 3000.0,
      'details': {'Mne': 1.2e7},
    };
    return PurlinResult.fromJson({
      'status': 'FAIL',
      'label': 'AISI S100-16 (2020) Direct Strength Method, LRFD (fake)',
      'ratio': 1.23,
      'governing': 'flexure_out',
      'checks': [
        check('flexure_in', 0.87, 'F4.1'),
        check('flexure_out', 1.23, 'F2.1'),
      ],
      'deflections': [check('deflection', 0.5, 'L2')],
      'buckling': {'My': 1.5e7, 'Mcrl/My': 1.58, 'Lcrl': 111.0},
      'combinations': [
        {
          'id': 'L3',
          'name': '1.2D + 1.6Lr',
          'factors': {'D': 1.2, 'Lr': 1.6},
        },
      ],
      'warnings': <String>[],
      'notes': ['Web crippling (G5) is not checked'],
    });
  }

  final connectionRequests = <(String, Map<String, dynamic>)>[];

  @override
  Future<ConnectionResult> designConnection(
    String type,
    Map<String, dynamic> body,
  ) async {
    _check();
    connectionRequests.add((type, body));
    final base = type == 'base-plate';
    return ConnectionResult.fromJson({
      'connection': type.replaceAll('-', '_'),
      'status': base ? 'INCOMPLETE' : 'PASS',
      'label': 'AISC 360-22 Chapter J, ${body['method']} (fake)',
      'ratio': 0.62,
      'governing': base ? 'concrete_bearing' : 'bolts',
      'checks': [
        {
          'name': base ? 'concrete_bearing' : 'bolts',
          'clause': base ? 'J8, Eq. J8-2' : 'J3.7, Eq. J3-1',
          'limit_state': base ? 'concrete crushing' : 'bolt shear rupture',
          'demand': 62e3,
          'capacity': 100e3,
          'ratio': 0.62,
          'details': {'Ab': 314.16},
        },
      ],
      'not_checked': base
          ? ['Base plate bending: needs AISC Design Guide 1']
          : <String>[],
      'warnings': <String>[],
      'notes': ['fake note'],
    });
  }

  // ---------------------------------------------------------------- Phase 7

  static final tinyPng = base64Decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4//8/AAX+Av4N70a4AAAAAElFTkSuQmCC',
  );

  /// (number, format, sheet) of every render request.
  final renderRequests = <(String, String, int)>[];

  @override
  Future<List<DrawingInfo>> listDrawings(Map<String, dynamic> document) async {
    _check();
    final saved =
        ((document['settings'] as Map?)?['connections'] as Map?) ?? const {};
    DrawingInfo d(String n, String t, String k, bool ok, [String r = '']) =>
        DrawingInfo.fromJson({
          'number': n,
          'title': t,
          'kind': k,
          'available': ok,
          'reason': r,
        });
    return [
      d('GA-01', 'Column and anchor rod layout', 'ga', true),
      d('GA-05', 'Member and section schedules', 'schedule', true),
      d(
        'CD-01',
        'Typical column base plate detail',
        'detail',
        saved.containsKey('base_plate'),
        'No saved design for this connection (Connections screen > Save).',
      ),
    ];
  }

  @override
  Future<DrawingFile> renderDrawing(
    Map<String, dynamic> document,
    String number,
    String format, {
    int sheet = 0,
    int dpi = 150,
  }) async {
    _check();
    renderRequests.add((number, format, sheet));
    return DrawingFile(
      bytes: format == 'png'
          ? tinyPng
          : Uint8List.fromList(utf8.encode('%PDF fake')),
      fileName: 'Shed_$number.$format',
      sheetCount: number == 'GA-05' ? 2 : 1,
    );
  }

  // ---------------------------------------------------------------- Phase 8

  /// includeDrawings of every report request.
  final reportRequests = <bool>[];

  @override
  Future<ReportFile> generateReport(
    Map<String, dynamic> document, {
    bool includeDrawings = true,
  }) async {
    _check();
    reportRequests.add(includeDrawings);
    final name = (document['project'] as Map)['name'] as String;
    return ReportFile(
      bytes: Uint8List.fromList(utf8.encode('%PDF fake report')),
      fileName: '${name}_RevA_report.pdf',
      pages: includeDrawings ? 30 : 24,
      status: 'FAIL',
      items: 12,
      fails: 2,
      maxRatio: 1.957,
    );
  }

  /// Files "saved" through the file saver: (name, bytes, mime type).
  final savedFiles = <(String, Uint8List, String)>[];

  Future<bool> saveFile(String name, Uint8List bytes, String mime) async {
    savedFiles.add((name, bytes, mime));
    return true;
  }
}
