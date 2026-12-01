import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:steel_design_pro/data/models.dart';
import 'package:steel_design_pro/features/model/model_edits.dart';

import '../support/fakes.dart';
import '../support/harness.dart';

Future<(FakeApiClient, String)> _projectWithFrame(WidgetTester tester) async {
  final api = FakeApiClient();
  final env = await api.createProject(NewProjectRequest(name: 'Shed'));
  final gen = await api.generateTemplate('frame-building', {});
  await api.saveProject(
    env.document.withModel(
      applyTemplate(env.document.model.json, 'frame-building', {}, gen),
    ),
    expectedVersion: env.version,
  );
  await pumpApp(tester, api: api);
  for (final key in ['tile-open']) {
    await tester.tap(find.byKey(Key(key)));
    await tester.pumpAndSettle();
  }
  await tester.tap(find.text('Shed'));
  await tester.pumpAndSettle();
  await _tap(tester, 'open-model');
  await _tap(tester, 'btn-loads');
  return (api, env.document.id);
}

Future<void> _tap(WidgetTester tester, String key) async {
  await tester.ensureVisible(find.byKey(Key(key)));
  await tester.tap(find.byKey(Key(key)));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('area load, seismic case, combinations and delete', (
    tester,
  ) async {
    final (api, id) = await _projectWithFrame(tester);
    expect(find.text('No load cases yet'), findsOneWidget);

    // Dead load 0.15 kPa on a single frame needs the tributary width (m)
    await _tap(tester, 'add-area');
    await tester.enterText(find.byKey(const Key('load-q')), '0.15');
    await tester.enterText(find.byKey(const Key('load-single_width')), '6');
    await _tap(tester, 'btn-load-ok');
    final (gen, body) = api.loadRequests.single;
    expect(gen, 'area');
    expect(body['q_kPa'], 0.15);
    expect(body['single_width'], 6000);
    expect(body['type'], 'D');
    expect(api.store[id]!.document.model.loadCases.single.id, 'D');
    expect(find.byKey(const Key('case-D')), findsOneWidget);
    // load diagram of the new case is shown on the model
    expect(find.text('Loads of case D'), findsOneWidget);

    await _tap(tester, 'add-seismic');
    for (final (k, v) in [
      ('sds', '0.5'),
      ('sd1', '0.3'),
      ('s1', '0.2'),
      ('r', '3.5'),
    ]) {
      await tester.enterText(find.byKey(Key('load-$k')), v);
    }
    await _tap(tester, 'btn-load-ok');
    final seismic = api.loadRequests.last.$2;
    expect(seismic['dead_cases'], ['D']);
    expect(seismic['risk_category'], 'II');
    expect(seismic['tl'], 8);
    expect(find.textContaining('NOT VALIDATED'), findsWidgets);

    await _tap(tester, 'btn-combine');
    await _tap(tester, 'btn-combine-ok');
    expect(api.lastCombinationRequest!['lrfd'], isTrue);
    expect(api.lastCombinationRequest!['asd'], isFalse);
    expect(api.lastCombinationRequest!['sds'], 0.5);
    expect(find.byKey(const Key('combo-L1')), findsOneWidget);
    expect(api.store[id]!.document.model.combinations, hasLength(1));

    // Deleting a case clears the combinations
    await _tap(tester, 'delete-EX');
    await _tap(tester, 'btn-confirm');
    final model = api.store[id]!.document.model;
    expect(model.loadCases.map((c) => c.id), ['D']);
    expect(model.combinations, isEmpty);
  });

  testWidgets('replacing a load case asks first', (tester) async {
    final (api, id) = await _projectWithFrame(tester);
    for (var i = 0; i < 2; i++) {
      await _tap(tester, 'add-roofLive');
      await tester.enterText(find.byKey(const Key('load-single_width')), '6');
      await _tap(tester, 'btn-load-ok');
    }
    expect(find.text('Replace load case Lr?'), findsOneWidget);
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(api.store[id]!.document.model.loadCases, hasLength(1));
  });

  testWidgets('wind cases from Chapter 28 replace the previous set', (
    tester,
  ) async {
    final (api, id) = await _projectWithFrame(tester);
    for (var i = 0; i < 2; i++) {
      await _tap(tester, 'add-wind');
      for (final (k, v) in [
        ('v', '45'),
        ('single_width', '6'),
        ('building_length', '36'),
      ]) {
        await tester.enterText(find.byKey(Key('load-$k')), v);
      }
      await _tap(tester, 'btn-load-ok');
    }
    final (gen, body) = api.loadRequests.last;
    expect(gen, 'wind/low-rise');
    expect(body['v'], 45);
    expect(body['exposure'], 'C');
    expect(body['enclosure'], 'enclosed');
    expect(body['building_length'], 36000);
    expect(body['kzt'], 1);
    expect(body.containsKey('ground_elevation_m'), isFalse);
    expect(find.text('Replace the wind load cases?'), findsOneWidget);
    await _tap(tester, 'btn-confirm');
    final cases = api.store[id]!.document.model.loadCases;
    expect(cases.map((c) => c.id), ['W1', 'W2']);
    expect(find.byKey(const Key('case-W1')), findsOneWidget);
  });
}
