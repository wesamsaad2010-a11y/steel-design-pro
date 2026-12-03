import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';

import '../data/analysis.dart';
import '../data/coldformed.dart';
import '../data/connections.dart';
import '../data/design.dart';
import '../data/drawings.dart';
import '../data/models.dart';
import '../data/reports.dart';
import '../data/structural.dart';

/// Error raised for any failed API call, with a message safe to show the user.
class ApiException implements Exception {
  ApiException(this.message, {this.statusCode, this.offline = false});

  final String message;
  final int? statusCode;
  final bool offline;

  bool get isConflict => statusCode == 409;

  @override
  String toString() => message;
}

/// Thin typed wrapper over the Steel Design Pro REST API (v1).
class ApiClient {
  ApiClient({required String baseUrl, Dio? dio})
    : _dio =
          dio ??
          Dio(
            BaseOptions(
              baseUrl: _normalise(baseUrl),
              connectTimeout: const Duration(seconds: 5),
              receiveTimeout: const Duration(seconds: 30),
              contentType: 'application/json',
            ),
          );

  final Dio _dio;

  static String _normalise(String url) {
    final trimmed = url.trim().replaceAll(RegExp(r'/+$'), '');
    return '$trimmed/api/v1';
  }

  Future<T> _call<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (e) {
      final response = e.response;
      if (response == null) {
        throw ApiException('Cannot reach the engine server', offline: true);
      }
      Object? data = response.data;
      if (data is List<int>) {
        // binary endpoints (drawings) return their errors as JSON bytes
        try {
          data = jsonDecode(utf8.decode(data));
        } on FormatException {
          data = null;
        }
      }
      final detail = data is Map ? data['detail'] : null;
      String message;
      if (detail is String) {
        message = detail;
      } else if (detail is Map && detail['message'] is String) {
        message = detail['message'] as String;
      } else if (detail is List && detail.isNotEmpty) {
        message = detail
            .map(
              (d) => d is Map
                  ? '${(d['loc'] as List?)?.join('.')}: ${d['msg']}'
                  : '$d',
            )
            .join('\n');
      } else {
        message = 'Server error ${response.statusCode}';
      }
      throw ApiException(message, statusCode: response.statusCode);
    }
  }

  Future<EngineHealth> health() => _call(() async {
    final r = await _dio.get<Map<String, dynamic>>('/health');
    return EngineHealth.fromJson(r.data!);
  });

  Future<List<ProjectSummary>> listProjects({bool includeArchived = false}) =>
      _call(() async {
        final r = await _dio.get<List<dynamic>>(
          '/projects',
          queryParameters: {'include_archived': includeArchived},
        );
        return r.data!
            .map((e) => ProjectSummary.fromJson(e as Map<String, dynamic>))
            .toList();
      });

  Future<ProjectEnvelope> createProject(NewProjectRequest request) =>
      _call(() async {
        final r = await _dio.post<Map<String, dynamic>>(
          '/projects',
          data: request.toJson(),
        );
        return ProjectEnvelope.fromJson(r.data!);
      });

  Future<ProjectEnvelope> getProject(String id) => _call(() async {
    final r = await _dio.get<Map<String, dynamic>>('/projects/$id');
    return ProjectEnvelope.fromJson(r.data!);
  });

  Future<ProjectEnvelope> saveProject(
    ProjectDocument doc, {
    int? expectedVersion,
  }) => _call(() async {
    final r = await _dio.put<Map<String, dynamic>>(
      '/projects/${doc.id}',
      data: {'expected_version': expectedVersion, 'document': doc.json},
    );
    return ProjectEnvelope.fromJson(r.data!);
  });

  Future<ProjectEnvelope> duplicateProject(String id, {String? name}) =>
      _call(() async {
        final r = await _dio.post<Map<String, dynamic>>(
          '/projects/$id/duplicate',
          data: name == null ? null : {'name': name},
        );
        return ProjectEnvelope.fromJson(r.data!);
      });

  Future<ProjectEnvelope> setArchived(String id, bool archived) =>
      _call(() async {
        final r = await _dio.post<Map<String, dynamic>>(
          '/projects/$id/${archived ? 'archive' : 'unarchive'}',
        );
        return ProjectEnvelope.fromJson(r.data!);
      });

  /// Returns the exported `.sdp.json` file as bytes.
  Future<Uint8List> exportProject(String id) => _call(() async {
    final r = await _dio.get<List<int>>(
      '/projects/$id/export',
      options: Options(responseType: ResponseType.bytes),
    );
    return Uint8List.fromList(r.data!);
  });

  Future<ProjectEnvelope> importProject(Uint8List fileBytes) => _call(() async {
    final Object? decoded;
    try {
      decoded = jsonDecode(utf8.decode(fileBytes));
    } on FormatException {
      throw ApiException('The file is not valid JSON');
    }
    if (decoded is! Map<String, dynamic>) {
      throw ApiException('The file does not contain a project document');
    }
    final r = await _dio.post<Map<String, dynamic>>(
      '/projects/import',
      data: decoded,
    );
    return ProjectEnvelope.fromJson(r.data!);
  });

  // ---------------------------------------------------------------- Phase 2

  Future<List<MaterialInfo>> materials() => _call(() async {
    final r = await _dio.get<List<dynamic>>('/materials');
    return r.data!.map((e) => MaterialInfo(e as Map<String, dynamic>)).toList();
  });

  Future<List<SectionFamily>> sectionFamilies() => _call(() async {
    final r = await _dio.get<List<dynamic>>('/sections/families');
    return r.data!
        .map((e) => SectionFamily.fromJson(e as Map<String, dynamic>))
        .toList();
  });

  /// Searches a catalogue: [source] is `aisc` or `en`.
  Future<List<SectionProps>> searchSections(
    String source, {
    String? family,
    String query = '',
    int limit = 200,
  }) => _call(() async {
    final r = await _dio.get<List<dynamic>>(
      '/sections/$source',
      queryParameters: {'family': ?family, 'q': query, 'limit': limit},
    );
    return r.data!.map((e) => SectionProps(e as Map<String, dynamic>)).toList();
  });

  /// Properties of a project section definition (any kind).
  Future<SectionProps> sectionProperties(Map<String, dynamic> section) =>
      _call(() async {
        final r = await _dio.post<Map<String, dynamic>>(
          '/sections/properties',
          data: section,
        );
        return SectionProps(r.data!);
      });

  /// Runs a geometry template (`frame-building`, `canopy` or `truss`).
  Future<TemplateResult> generateTemplate(
    String name,
    Map<String, dynamic> params,
  ) => _call(() async {
    final r = await _dio.post<Map<String, dynamic>>(
      '/templates/$name',
      data: params,
    );
    return TemplateResult.fromJson(r.data!);
  });

  Future<List<ModelIssue>> checkModel(Map<String, dynamic> model) =>
      _call(() async {
        final r = await _dio.post<List<dynamic>>('/model/check', data: model);
        return r.data!
            .map((e) => ModelIssue.fromJson(e as Map<String, dynamic>))
            .toList();
      });

  // ---------------------------------------------------------------- Phase 3

  /// Runs a load generator: `area`, `roof-live` or `seismic-elf`.
  Future<Map<String, dynamic>> generateLoadCase(
    String generator,
    Map<String, dynamic> body,
  ) => _call(() async {
    final r = await _dio.post<Map<String, dynamic>>(
      '/loads/$generator',
      data: body,
    );
    return r.data!;
  });

  /// Generators that return several load cases (e.g. wind/low-rise).
  Future<List<Map<String, dynamic>>> generateLoadCases(
    String generator,
    Map<String, dynamic> body,
  ) => _call(() async {
    final r = await _dio.post<List<dynamic>>('/loads/$generator', data: body);
    return r.data!.cast<Map<String, dynamic>>();
  });

  Future<List<Map<String, dynamic>>> loadCombinations(
    Map<String, dynamic> body,
  ) => _call(() async {
    final r = await _dio.post<List<dynamic>>('/loads/combinations', data: body);
    return r.data!.cast<Map<String, dynamic>>();
  });

  // ---------------------------------------------------------------- Phase 4

  /// Runs a first-order (or second-order) elastic analysis of [model].
  /// Second-order runs each combination on its own and can take a while.
  Future<AnalysisResults> runAnalysis(
    Map<String, dynamic> model, {
    bool secondOrder = false,
  }) => _call(() async {
    final r = await _dio.post<Map<String, dynamic>>(
      '/analysis/run',
      data: {'model': model, 'second_order': secondOrder},
      options: Options(receiveTimeout: const Duration(minutes: 5)),
    );
    return AnalysisResults.fromJson(r.data!);
  });

  // ---------------------------------------------------------------- Phase 5

  /// Designs every member to AISC 360-22 (Direct Analysis Method).
  Future<DesignResults> runDesign(
    Map<String, dynamic> model, {
    required String method,
    Map<String, dynamic> limits = const {},
  }) => _call(() async {
    final r = await _dio.post<Map<String, dynamic>>(
      '/design/run',
      data: {'model': model, 'method': method, 'limits': limits},
      options: Options(receiveTimeout: const Duration(minutes: 5)),
    );
    return DesignResults.fromJson(r.data!);
  });

  /// ASCE 7-22 Chapter 30 Part 1 components-and-cladding pressures for a
  /// purlin (`roof`) or girt (`wall`).
  Future<CCPressures> windCC(Map<String, dynamic> body) => _call(() async {
    final r = await _dio.post<Map<String, dynamic>>(
      '/coldformed/wind-cc',
      data: body,
    );
    return CCPressures.fromJson(r.data!);
  });

  /// Designs a simple-span cold-formed purlin or girt to AISI S100-16.
  Future<PurlinResult> designPurlin(Map<String, dynamic> body) =>
      _call(() async {
        final r = await _dio.post<Map<String, dynamic>>(
          '/coldformed/purlin',
          data: body,
          options: Options(receiveTimeout: const Duration(minutes: 2)),
        );
        return PurlinResult.fromJson(r.data!);
      });

  // ---------------------------------------------------------------- Phase 6

  /// Designs a connection to AISC 360-22 Chapter J: [type] is `shear-tab`,
  /// `gusset` or `base-plate`.
  Future<ConnectionResult> designConnection(
    String type,
    Map<String, dynamic> body,
  ) => _call(() async {
    final r = await _dio.post<Map<String, dynamic>>(
      '/connections/$type',
      data: body,
    );
    return ConnectionResult.fromJson(r.data!);
  });

  // ---------------------------------------------------------------- Phase 7

  /// Drawings that can be produced for [document], with the reason for those
  /// that cannot.
  Future<List<DrawingInfo>> listDrawings(Map<String, dynamic> document) =>
      _call(() async {
        final r = await _dio.post<List<dynamic>>(
          '/drawings/list',
          data: {'document': document},
        );
        return r.data!
            .map((e) => DrawingInfo.fromJson(e as Map<String, dynamic>))
            .toList();
      });

  /// Renders drawing [number] (or `ALL`, PDF only) as [format]: `pdf`,
  /// `dxf`, `svg` or `png`. [sheet] selects a sheet of a multi-sheet drawing.
  Future<DrawingFile> renderDrawing(
    Map<String, dynamic> document,
    String number,
    String format, {
    int sheet = 0,
    int dpi = 150,
  }) => _call(() async {
    final r = await _dio.post<List<int>>(
      '/drawings/render',
      data: {
        'document': document,
        'number': number,
        'format': format,
        'sheet': sheet,
        'dpi': dpi,
      },
      options: Options(
        responseType: ResponseType.bytes,
        receiveTimeout: const Duration(minutes: 2),
      ),
    );
    final cd = r.headers.value('content-disposition') ?? '';
    final name = RegExp(r'filename="([^"]+)"').firstMatch(cd)?.group(1);
    return DrawingFile(
      bytes: Uint8List.fromList(r.data!),
      fileName: name ?? '$number.$format',
      sheetCount: int.tryParse(r.headers.value('x-sheet-count') ?? '') ?? 1,
    );
  });

  // ---------------------------------------------------------------- Phase 8

  /// The structural calculation report (PDF) of a project document. Every
  /// calculation is re-run by the engine.
  Future<ReportFile> generateReport(
    Map<String, dynamic> document, {
    bool includeDrawings = true,
  }) => _call(() async {
    final r = await _dio.post<List<int>>(
      '/reports/pdf',
      data: {'document': document, 'include_drawings': includeDrawings},
      options: Options(
        responseType: ResponseType.bytes,
        receiveTimeout: const Duration(minutes: 5),
      ),
    );
    final cd = r.headers.value('content-disposition') ?? '';
    final name = RegExp(r'filename="([^"]+)"').firstMatch(cd)?.group(1);
    String h(String k) => r.headers.value(k) ?? '';
    return ReportFile(
      bytes: Uint8List.fromList(r.data!),
      fileName: name ?? 'report.pdf',
      pages: int.tryParse(h('x-report-pages')) ?? 0,
      status: h('x-report-status'),
      items: int.tryParse(h('x-report-items')) ?? 0,
      fails: int.tryParse(h('x-report-fails')) ?? 0,
      maxRatio: double.tryParse(h('x-report-max-ratio')),
    );
  });
}
