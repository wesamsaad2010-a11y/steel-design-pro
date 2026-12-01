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

/// A portal frame with a dead load case and, unless [withCombos] is false,
/// one LRFD combination, opened on the model page.
Future<(FakeApiClient, String)> _openModel(
  WidgetTester tester, {
  bool withCombos = true,
}) async {
  final api = FakeApiClient();
  final env = await api.createProject(NewProjectRequest(name: 'Shed'));
  final gen = await api.generateTemplate('frame-building', {});
  var model = applyTemplate(env.document.model.json, 'frame-building', {}, gen);
  final dead = await api.generateLoadCase('area', {
    'model': model,
    'case_id': 'D',
    'type': 'D',
    'q_kPa': 0.15,
  });
  model = upsertLoadCase(model, dead);
  if (withCombos) {
    model = setCombinations(model, [
      {
        'id': 'C1',
        'name': '1.4D',
        'method': 'LRFD',
        'factors': {'D': 1.4},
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
  return (api, env.document.id);
}

void main() {
  testWidgets('design button needs combinations', (tester) async {
    await _openModel(tester, withCombos: false);
    final button = tester.widget<ButtonStyleButton>(
      find.byKey(const Key('btn-design')),
    );
    expect(button.onPressed, isNull);
  });

  testWidgets('set design lengths and limits, run, inspect a member', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1200, 3000);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final (api, id) = await _openModel(tester);
    await _tap(tester, 'btn-design');
    expect(find.byKey(const Key('design-needs-combos')), findsNothing);

    // rafters braced at 1.5 m on the top flange (units: metric, m)
    await _tap(tester, 'design-role-rafter');
    await tester.enterText(find.byKey(const Key('design-field-lb_pos')), '1.5');
    await _tap(tester, 'design-dialog-ok');
    final saved = api.store[id]!.document.model.json;
    final entries = (saved['member_design'] as List).cast<Map>();
    expect(entries, isNotEmpty);
    expect(entries.every((e) => e['lb_pos'] == 1500.0), isTrue);
    expect(entries.first.containsKey('lc_major'), isFalse);

    // a zero ratio is refused
    await _tap(tester, 'design-limits');
    await tester.enterText(
      find.byKey(const Key('design-field-vertical_ratio')),
      '0',
    );
    await tester.tap(find.byKey(const Key('design-dialog-ok')));
    await tester.pumpAndSettle();
    expect(find.text('Must be greater than zero'), findsOneWidget);
    await tester.enterText(
      find.byKey(const Key('design-field-vertical_ratio')),
      '240',
    );
    await _tap(tester, 'design-dialog-ok');
    expect(api.store[id]!.document.serviceability['vertical_ratio'], 240.0);

    await _tap(tester, 'btn-run-design');
    final (model, method, limits) = api.designRequests.single;
    expect(method, 'LRFD');
    expect(limits['vertical_ratio'], 240.0);
    expect(limits['drift_ratio'], 100.0);
    expect((model['member_design'] as List), isNotEmpty);

    expect(find.text('Direct Analysis Method (fake)'), findsOneWidget);
    expect(find.textContaining('2 second-order analyses'), findsOneWidget);
    expect(find.textContaining('NOT VALIDATED'), findsWidgets);
    final members = (model['members'] as List).length;
    expect(
      find.text('${members - 1} pass · 1 fail · 0 not checked'),
      findsOneWidget,
    );
    expect(find.byKey(const Key('serviceability-table')), findsOneWidget);

    // the failing member is listed first; open its checks
    await _tap(tester, 'design-member-1');
    expect(find.byKey(const Key('design-member-card')), findsOneWidget);
    expect(find.textContaining('Flexure x-x: 1.250'), findsOneWidget);
    await _tap(tester, 'check-1-flexure_major');
    expect(find.textContaining('Cb'), findsWidgets);
  });

  testWidgets('engine errors are shown', (tester) async {
    final (api, _) = await _openModel(tester);
    await _tap(tester, 'btn-design');
    api.online = false;
    await _tap(tester, 'btn-run-design');
    expect(find.byKey(const Key('design-error')), findsOneWidget);
  });
}
