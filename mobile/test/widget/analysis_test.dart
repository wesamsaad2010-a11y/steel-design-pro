import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:steel_design_pro/data/models.dart';
import 'package:steel_design_pro/features/model/model_edits.dart';

import '../support/fakes.dart';
import '../support/harness.dart';

Future<void> _tap(WidgetTester tester, String key) async {
  await tester.ensureVisible(find.byKey(Key(key)));
  await tester.tap(find.byKey(Key(key)));
  await tester.pumpAndSettle();
}

/// A frame with a dead load case (wind case NOT VALIDATED) and one
/// combination, opened on the analysis page.
Future<FakeApiClient> _openAnalysis(
  WidgetTester tester, {
  bool withLoads = true,
}) async {
  final api = FakeApiClient();
  final env = await api.createProject(NewProjectRequest(name: 'Shed'));
  final gen = await api.generateTemplate('frame-building', {});
  var model = applyTemplate(env.document.model.json, 'frame-building', {}, gen);
  if (withLoads) {
    final dead = await api.generateLoadCase('area', {
      'model': model,
      'case_id': 'D',
      'type': 'D',
      'q_kPa': 0.15,
      'self_weight': true,
    });
    model = upsertLoadCase(model, dead);
    model = upsertLoadCase(model, {
      ...dead,
      'id': 'W1',
      'type': 'W',
      'self_weight': false,
      'status': 'NOT_VALIDATED',
    });
    model = setCombinations(model, [
      {
        'id': 'L1',
        'name': '1.4D',
        'method': 'LRFD',
        'factors': {'D': 1.4, 'W1': 1.0},
      },
    ]);
  }
  await api.saveProject(
    env.document.withModel(model),
    expectedVersion: env.version,
  );
  await pumpApp(tester, api: api);
  await _tap(tester, 'tile-open');
  await tester.tap(find.text('Shed'));
  await tester.pumpAndSettle();
  await _tap(tester, 'open-model');
  return api;
}

void main() {
  testWidgets('analysis button needs load cases', (tester) async {
    await _openAnalysis(tester, withLoads: false);
    final button = tester.widget<ButtonStyleButton>(
      find.byKey(const Key('btn-analysis')),
    );
    expect(button.onPressed, isNull);
  });

  testWidgets('run second-order analysis and inspect results', (tester) async {
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final api = await _openAnalysis(tester);
    await _tap(tester, 'btn-analysis');
    expect(find.text('Analysis'), findsWidgets);

    await _tap(tester, 'switch-second-order');
    await _tap(tester, 'btn-run-analysis');
    final (model, secondOrder) = api.analysisRequests.single;
    expect(secondOrder, isTrue);
    expect((model['load_cases'] as List).first['self_weight'], isTrue);

    expect(find.text('Second-order elastic analysis (fake)'), findsOneWidget);
    // combination first, with the second-order iteration summary
    expect(find.textContaining('3 iterations'), findsOneWidget);
    expect(find.textContaining('Equilibrium check passed'), findsOneWidget);
    expect(find.textContaining('Max. displacement 5 mm'), findsOneWidget);
    // a combination that uses a NOT VALIDATED case says so
    expect(find.byKey(const Key('results-unvalidated')), findsOneWidget);
    // reactions in kN and kN·m (2D frame: Fx, Fz, My)
    expect(find.text('Fz (kN)'), findsOneWidget);
    expect(find.text('My (kN·m)'), findsWidgets);
    expect(find.text('20'), findsWidgets); // 2e4 N = 20 kN

    // moment diagram, then pick a member for its station values
    await _tap(tester, 'mode-momentY');
    expect(find.byKey(const Key('mode-shearY')), findsNothing); // 2D only
    final canvas = find.byKey(const Key('model-canvas'));
    await tester.ensureVisible(canvas);
    final box = tester.getRect(canvas);
    // the first column of the frame is at the left edge (margin 32 px)
    await tester.tapAt(Offset(box.left + 32, box.center.dy));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('member-table')), findsOneWidget);
    expect(find.text('-10'), findsWidgets); // N = -10 kN

    // switch to the dead load case: no unvalidated note
    await tester.ensureVisible(find.byKey(const Key('result-set')));
    await tester.tap(find.byKey(const Key('result-set')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Load case · D').last);
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('results-unvalidated')), findsNothing);
    expect(find.textContaining('iterations'), findsNothing);
  });

  testWidgets('engine errors are shown', (tester) async {
    final api = await _openAnalysis(tester);
    await _tap(tester, 'btn-analysis');
    api.online = false;
    await _tap(tester, 'btn-run-analysis');
    expect(find.byKey(const Key('analysis-error')), findsOneWidget);
  });
}
