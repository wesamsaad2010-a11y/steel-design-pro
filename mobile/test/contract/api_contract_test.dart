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
import 'package:steel_design_pro/data/structural.dart';
import 'package:steel_design_pro/features/coldformed/purlin_page.dart';
import 'package:steel_design_pro/features/connections/connection_specs.dart';
import 'package:steel_design_pro/features/model/model_edits.dart';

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
        isTrue,
      );
      expect(h.modules.firstWhere((m) => m.key == 'design').available, isTrue);
      expect(
        h.modules.firstWhere((m) => m.key == 'modelling').available,
        isTrue,
      );
    });

    test('materials and section families', () async {
      final mats = await api.materials();
      expect(
        mats.map((m) => m.id),
        containsAll(['A992', 'S355', 'A653-SS50-1']),
      );
      final fams = await api.sectionFamilies();
      expect(fams.firstWhere((f) => f.key == 'BUILT_UP_I').available, isTrue);
      final w = fams.firstWhere((f) => f.key == 'W');
      if (w.available) {
        final hits = await api.searchSections(
          'aisc',
          family: 'W',
          query: 'W18X35',
        );
        expect(hits.first.designation, 'W18X35');
      }
      final ipe = fams.firstWhere((f) => f.key == 'IPE');
      if (ipe.available) {
        final hits = await api.searchSections(
          'en',
          family: 'IPE',
          query: 'IPE 300',
        );
        expect(hits.map((h) => h.designation), contains('IPE 300'));
      }
      final bu = await api.sectionProperties({
        'kind': 'built_up_i',
        'id': 'B1',
        'd': 600,
        'bf_top': 200,
        'tf_top': 12,
        'bf_bot': 200,
        'tf_bot': 12,
        'tw': 8,
      });
      // A = 2 x 200 x 12 + (600 - 24) x 8
      expect(bu['A'], closeTo(9408, 1e-6));
    });

    test('template -> save -> assign -> check', () async {
      final params = <String, dynamic>{
        'roof': 'gable',
        'width': 24000,
        'eave_height': 7000,
        'ridge_height': 8200,
        'single_frame': true,
      };
      final gen = await api.generateTemplate('frame-building', params);
      expect(StructuralModel(gen.model).roleCounts, {'column': 2, 'rafter': 2});
      final created = await api.createProject(NewProjectRequest(name: 'Frame'));
      var model = applyTemplate(
        created.document.model.json,
        'frame-building',
        params,
        gen,
      );
      for (final role in ['column', 'rafter']) {
        model = assignRole(
          model,
          role,
          section: {
            'kind': 'built_up_i',
            'd': 600,
            'bf_top': 200,
            'tf_top': 12,
            'bf_bot': 200,
            'tf_bot': 12,
            'tw': 8,
          },
          materialId: 'A572-50',
        );
      }
      final saved = await api.saveProject(
        created.document.withModel(model),
        expectedVersion: created.version,
      );
      expect(saved.document.model.members, hasLength(4));
      expect(saved.document.model.sections, hasLength(1));
      final issues = await api.checkModel(saved.document.model.json);
      expect(issues, isEmpty);

      // Phase 3: loads on the saved frame, then combinations, saved back
      final dead = await api.generateLoadCase('area', {
        'model': saved.document.model.json,
        'case_id': 'D',
        'type': 'D',
        'q_kPa': 0.15,
        'single_width': 6000,
        'self_weight': true,
      });
      var withLoads = upsertLoadCase(saved.document.model.json, dead);
      final quake = await api.generateLoadCase('seismic-elf', {
        'model': withLoads,
        'case_id': 'EX',
        'direction': 'X',
        'sds': 0.5,
        'sd1': 0.3,
        's1': 0.2,
        'tl': 8,
        'r': 3.5,
        'risk_category': 'II',
        'period_type': 'steel_moment_frame',
        'dead_cases': ['D'],
      });
      expect(quake['status'], 'VALIDATED');
      withLoads = upsertLoadCase(withLoads, quake);
      final wind = await api.generateLoadCases('wind/low-rise', {
        'model': withLoads,
        'v': 45.0,
        'exposure': 'C',
        'enclosure': 'enclosed',
        'single_width': 6000,
        'building_length': 36000,
        'case_prefix': 'W',
      });
      expect(wind, hasLength(18));
      withLoads = replaceLoadCases(withLoads, wind, (_) => false);
      final combos = await api.loadCombinations({
        'load_cases': withLoads['load_cases'],
        'asd': false,
        'sds': 0.5,
      });
      expect(combos.first['factors'], {'D': 1.4});
      withLoads = setCombinations(withLoads, combos);
      final again = await api.saveProject(
        saved.document.withModel(withLoads),
        expectedVersion: saved.version,
      );
      expect(again.document.model.loadCases, hasLength(20));
      expect(again.document.model.combinations, hasLength(combos.length));

      // Phase 4: analysis of the saved frame, first- and second-order
      final first = await api.runAnalysis(again.document.model.json);
      expect(first.analysis, 'first_order_linear');
      expect(first.cases, hasLength(20));
      expect(first.combinations, hasLength(combos.length));
      expect(first.all.every((s) => s.equilibrium.ok), isTrue);
      final second = await api.runAnalysis(
        again.document.model.json,
        secondOrder: true,
      );
      expect(second.secondOrder, isTrue);
      expect(second.label, contains('Direct Analysis Method'));
      expect(second.combinations.first.iterations, greaterThan(0));

      // Phase 5: member design by the Direct Analysis Method
      final braced = setRoleDesignLengths(again.document.model.json, 'rafter', {
        'lb_pos': 1500.0,
        'lc_minor': 1500.0,
      });
      final design = await api.runDesign(
        braced,
        method: 'LRFD',
        limits: {'vertical_ratio': 240},
      );
      expect(design.label, contains('Direct Analysis Method'));
      expect(design.members, hasLength(4));
      expect(design.variants, greaterThanOrEqualTo(combos.length));
      for (final m in design.members) {
        expect(['PASS', 'FAIL'], contains(m.status));
        expect(m.ratio, isNotNull);
        expect(m.checks.map((c) => c.name), contains('flexure_major'));
      }
      final rafter = design.members.firstWhere((m) => m.role == 'rafter');
      expect(rafter.lengths['Lb+z'], 1500.0);
      expect(rafter.lengths['Lcy'], 1500.0);
      // wind cases from Chapter 27/28 are checked for column drift
      expect(design.serviceability.any((c) => c.kind == 'drift'), isTrue);

      // Phase 5: cold-formed purlin with Chapter 30 wind pressures
      final cc = await api.windCC({
        'surface': 'roof',
        'v': 45.0,
        'exposure': 'C',
        'enclosure': 'enclosed',
        'eave_height': 7000.0,
        'ridge_height': 8200.0,
        'roof_angle': 5.7,
        'span': 6000.0,
        'spacing': 1500.0,
      });
      expect(cc.figure, 'Figure 30.3-2A');
      final zone2 = cc.zones.firstWhere((z) => z.zone == '2');
      expect(zone2.pOut, lessThan(-0.766));
      final purlin = await api.designPurlin(
        purlinRequest('roof', {
          ...defaultPurlinInputs('roof'),
          'slope_deg': 5.7,
          'wind_in_kpa': zone2.pIn,
          'wind_out_kpa': zone2.pOut,
        }, 'LRFD'),
      );
      expect(['PASS', 'FAIL'], contains(purlin.status));
      expect(purlin.label, contains('AISI S100-16'));
      expect(
        purlin.checks.map((c) => c.name),
        containsAll(['flexure_in', 'flexure_out', 'shear', 'bending_shear']),
      );
      expect(purlin.buckling['Mcrd/My'], greaterThan(0));

      // Phase 6: connections, with the app's defaults
      for (final c in connectionTypes) {
        final r = await api.designConnection(
          c.path,
          connectionRequest(connectionDefaults(c.key), 'LRFD'),
        );
        expect(r.connection, c.key);
        expect(r.label, contains('AISC'));
        expect(r.checks, isNotEmpty);
        // the app's defaults are complete designs in LRFD
        expect(r.status, 'PASS', reason: c.key);
        expect(r.notChecked, isEmpty, reason: c.key);
      }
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

    test('drawings and report: list, preview, exports and errors', () async {
      final params = <String, dynamic>{
        'roof': 'gable',
        'width': 20000,
        'length': 30000,
        'bays': 5,
        'eave_height': 6000,
        'ridge_height': 7000,
        'bracing_bays': [1],
      };
      final gen = await api.generateTemplate('frame-building', params);
      final created = await api.createProject(
        NewProjectRequest(name: 'Dammam Shed'),
      );
      var model = applyTemplate(
        created.document.model.json,
        'frame-building',
        params,
        gen,
      );
      for (final role in ['column', 'rafter', 'brace', 'strut', 'eave_strut']) {
        model = assignRole(
          model,
          role,
          section: {'kind': 'aisc', 'designation': 'W12X40'},
          materialId: 'A992',
        );
      }
      final doc = created.document
          .withModel(model)
          .withConnection('base_plate', connectionDefaults('base_plate'))
          .withConnection('end_plate', connectionDefaults('end_plate'));
      final saved = await api.saveProject(
        doc,
        expectedVersion: created.version,
      );
      final json = saved.document.json;
      final list = {for (final d in await api.listDrawings(json)) d.number: d};
      for (final n in [
        'GA-01',
        'GA-02',
        'GA-03',
        'GA-04',
        'GA-05',
        'CD-01',
        'CD-02',
      ]) {
        expect(list[n]!.available, isTrue, reason: '$n ${list[n]!.reason}');
      }
      expect(list['CD-03']!.available, isFalse);
      expect(list['CD-03']!.reason, contains('No saved design'));
      final png = await api.renderDrawing(json, 'GA-02', 'png', dpi: 60);
      expect(png.bytes.sublist(1, 4), 'PNG'.codeUnits);
      expect(png.fileName, 'Dammam_Shed_GA-02.png');
      final pdf = await api.renderDrawing(json, 'ALL', 'pdf');
      expect(String.fromCharCodes(pdf.bytes.sublist(0, 4)), '%PDF');
      expect(pdf.sheetCount, 7);
      final dxf = await api.renderDrawing(json, 'CD-02', 'dxf');
      expect(utf8.decode(dxf.bytes), contains('S-BOLT'));
      // Phase 8: the report of the same project
      final rep = await api.generateReport(json, includeDrawings: false);
      expect(String.fromCharCodes(rep.bytes.sublist(0, 4)), '%PDF');
      expect(rep.fileName, 'Dammam_Shed_RevA_report.pdf');
      expect(rep.pages, greaterThan(5));
      expect([
        'PASS',
        'FAIL',
        'NOT_VALIDATED',
        'INCOMPLETE',
      ], contains(rep.status));
      await expectLater(
        api.renderDrawing(json, 'CD-03', 'png'),
        throwsA(
          isA<ApiException>().having(
            (e) => e.message,
            'message',
            contains('not available'),
          ),
        ),
      );
    });

    test('server validation errors reach the client', () async {
      await expectLater(
        api.createProject(NewProjectRequest(name: '')),
        throwsA(isA<ApiException>().having((e) => e.statusCode, 'status', 422)),
      );
    });
  }, skip: skip);
}
