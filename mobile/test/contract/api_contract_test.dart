// End-to-end contract test: the Dart client against a running engine server.
//
// Skipped unless SDP_TEST_SERVER is set, e.g.
//   SDP_TEST_SERVER=http://127.0.0.1:8000 flutter test test/contract
@Tags(['contract'])
library;

import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:steel_design_pro/core/api_client.dart';
import 'package:steel_design_pro/data/models.dart';

void main() {
  final server = Platform.environment['SDP_TEST_SERVER'];
  final skip = server == null ? 'SDP_TEST_SERVER not set' : null;

  group('engine API contract', () {
    late ApiClient api;
    setUp(() => api = ApiClient(baseUrl: server!));

    test('health reports codes and modules', () async {
      final h = await api.health();
      expect(h.codeSets, ['AISC 360-22 + ASCE 7-22']);
      expect(
        h.modules.firstWhere((m) => m.key == 'projects').available,
        isTrue,
      );
      expect(
        h.modules.firstWhere((m) => m.key == 'analysis').available,
        isFalse,
      );
    });

    test(
      'create, save, conflict, duplicate, archive, export, import',
      () async {
        final created = await api.createProject(
          NewProjectRequest(
            name: 'مستودع اختبار',
            buildingType: 'warehouse',
            method: 'ASD',
          ),
        );
        final doc = created.document;
        expect(doc.method, 'ASD');
        expect(doc.name, 'مستودع اختبار');

        final saved = await api.saveProject(
          doc.withProjectInfo({'location': 'Jeddah'}),
          expectedVersion: created.version,
        );
        expect(saved.version, created.version + 1);
        expect(saved.document.location, 'Jeddah');

        await expectLater(
          api.saveProject(doc, expectedVersion: created.version),
          throwsA(
            isA<ApiException>().having(
              (e) => e.isConflict,
              'isConflict',
              isTrue,
            ),
          ),
        );

        final dup = await api.duplicateProject(doc.id);
        expect(dup.document.id, isNot(doc.id));

        final archived = await api.setArchived(doc.id, true);
        expect(archived.document.archived, isTrue);
        final visible = await api.listProjects();
        expect(visible.any((p) => p.id == doc.id), isFalse);

        final bytes = await api.exportProject(doc.id);
        final exported = jsonDecode(utf8.decode(bytes)) as Map<String, dynamic>;
        expect((exported['project'] as Map)['name'], 'مستودع اختبار');
        final imported = await api.importProject(bytes);
        expect(imported.document.id, isNot(doc.id)); // never overwrites
      },
    );

    test('server validation errors reach the client', () async {
      await expectLater(
        api.createProject(NewProjectRequest(name: '')),
        throwsA(isA<ApiException>().having((e) => e.statusCode, 'status', 422)),
      );
    });
  }, skip: skip);
}
