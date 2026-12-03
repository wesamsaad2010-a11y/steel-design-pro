import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:steel_design_pro/data/models.dart';

import '../support/fakes.dart';
import '../support/harness.dart';

Future<(FakeApiClient, String)> _openProject(WidgetTester tester) async {
  final api = FakeApiClient();
  final env = await api.createProject(NewProjectRequest(name: 'Shed'));
  await pumpApp(tester, api: api);
  await tester.tap(find.byKey(const Key('tile-open')));
  await tester.pumpAndSettle();
  await tester.tap(find.text('Shed'));
  await tester.pumpAndSettle();
  return (api, env.document.id);
}

Future<void> _tapKey(WidgetTester tester, String key) async {
  await tester.ensureVisible(find.byKey(Key(key)));
  await tester.tap(find.byKey(Key(key)));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('generate geometry, save it, then see the model and its check', (
    tester,
  ) async {
    final (api, id) = await _openProject(tester);

    await _tapKey(tester, 'open-model');
    expect(find.byKey(const Key('model-empty')), findsOneWidget);

    await _tapKey(tester, 'btn-geometry');
    expect(find.text('Geometry templates'), findsWidgets);
    await tester.enterText(
      find.byKey(const ValueKey('frame-building-width-SI')),
      '30',
    );
    await _tapKey(tester, 'btn-generate');
    expect(api.lastTemplate, 'frame-building');
    expect(api.lastTemplateParams!['width'], 30000);
    expect(api.lastTemplateParams!['bracing_bays'], [1, 8]);
    expect(find.byKey(const Key('model-canvas')), findsOneWidget);
    expect(find.text('5 nodes · 4 members · 2 supports'), findsOneWidget);
    expect(find.text('0 errors · 4 warnings'), findsOneWidget);
    // the preview explains that sections are assigned after saving
    expect(find.byKey(const Key('sections-next-step')), findsOneWidget);
    expect(find.byKey(const Key('btn-assign-now')), findsNothing);

    await _tapKey(tester, 'btn-save-geometry');
    final saved = api.store[id]!.document;
    expect(saved.model.members, hasLength(4));
    expect(saved.model.template!['name'], 'frame_building');
    expect(api.store[id]!.version, 2);

    // Back on the model page: summary, view, and the engine check
    expect(find.byKey(const Key('model-summary')), findsOneWidget);
    expect(find.textContaining('2D frame (XZ)'), findsOneWidget);
    expect(find.text('0 errors · 4 warnings'), findsOneWidget);
    expect(api.checkedModels, isNotEmpty);
    expect(find.byKey(const Key('btn-assign-now')), findsOneWidget);

    // Tap the left column in the view to select it
    final canvas = tester.getRect(find.byKey(const Key('model-canvas')));
    await tester.tapAt(Offset(canvas.left + 32, canvas.center.dy + 40));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('member-card')), findsOneWidget);
    expect(find.text('Member 1'), findsOneWidget);
  });

  testWidgets('replacing existing geometry asks first', (tester) async {
    final (api, id) = await _openProject(tester);
    await _tapKey(tester, 'open-model');
    await _tapKey(tester, 'btn-geometry');
    await _tapKey(tester, 'btn-generate');
    await _tapKey(tester, 'btn-save-geometry');
    expect(api.store[id]!.version, 2);

    await _tapKey(tester, 'btn-geometry');
    await _tapKey(tester, 'btn-generate');
    await _tapKey(tester, 'btn-save-geometry');
    expect(find.text('Replace the existing geometry?'), findsOneWidget);
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(api.store[id]!.version, 2);

    await _tapKey(tester, 'btn-save-geometry');
    await _tapKey(tester, 'btn-confirm-replace');
    expect(api.store[id]!.version, 3);
  });

  testWidgets('assign a catalogue section and a material by role', (
    tester,
  ) async {
    final (api, id) = await _openProject(tester);
    await _tapKey(tester, 'open-model');
    await _tapKey(tester, 'btn-geometry');
    await _tapKey(tester, 'btn-generate');
    await _tapKey(tester, 'btn-save-geometry');

    await _tapKey(tester, 'btn-assign');
    expect(find.text('Section: Not assigned'), findsNWidgets(2));
    await _tapKey(tester, 'btn-section-column');
    expect(find.text('Choose a section'), findsOneWidget);
    await tester.tap(find.byKey(const Key('section-W18X35')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('prop-Ix')), findsOneWidget);
    expect(find.text('cm⁴'), findsWidgets);
    await _tapKey(tester, 'btn-use-section');
    expect(find.text('Section: W18X35'), findsOneWidget);

    await _tapKey(tester, 'material-rafter');
    await tester.tap(find.textContaining('S355 test grade').last);
    await tester.pumpAndSettle();

    await _tapKey(tester, 'btn-save-assign');
    final model = api.store[id]!.document.model;
    expect(model.sections.single, {
      'kind': 'aisc',
      'designation': 'W18X35',
      'id': 'S1',
    });
    expect(
      model.members.where((m) => m.role == 'column').map((m) => m.section),
      ['S1', 'S1'],
    );
    expect(
      model.members.where((m) => m.role == 'rafter').map((m) => m.material),
      ['S355', 'S355'],
    );
    expect(find.text('0 errors · 2 warnings'), findsOneWidget);
  });

  testWidgets(
    'section database: unavailable catalogues and built-up sections',
    (tester) async {
      await pumpApp(tester);
      await _tapKey(tester, 'tile-sections');
      expect(find.text('Section Database'), findsOneWidget);
      expect(find.byKey(const Key('section-W18X35')), findsOneWidget);

      await tester.tap(find.byKey(const Key('family-choice')));
      await tester.pumpAndSettle();
      expect(find.text('IPE (EN) · not imported'), findsOneWidget);
      await tester.tap(find.text('Built-up').last);
      await tester.pumpAndSettle();
      await _tapKey(tester, 'btn-calc-section');
      expect(find.byKey(const Key('prop-A')), findsOneWidget);
      expect(
        find.byKey(const Key('btn-use-section')),
        findsNothing,
      ); // browse mode
    },
  );

  testWidgets('section dimensions are entered in inches for US projects', (
    tester,
  ) async {
    await pumpApp(tester);
    // The picker route used by projects passes the project's units.
    GoRouter.of(tester.element(find.byType(Scaffold).first))
        .go('/sections/pick?units=US');
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('family-choice')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Built-up').last);
    await tester.pumpAndSettle();
    expect(find.text('Depth (in)'), findsOneWidget);
    expect(find.text('23.62'), findsOneWidget); // 600 mm default
  });
}
