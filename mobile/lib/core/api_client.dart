import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';

import '../data/models.dart';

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
      final detail = response.data is Map
          ? (response.data as Map)['detail']
          : null;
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
}
