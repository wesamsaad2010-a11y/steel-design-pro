import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:steel_design_pro/app/settings.dart';
import 'package:steel_design_pro/data/models.dart';

import '../support/fakes.dart';
import '../support/harness.dart';

void main() {
  testWidgets('dashboard shows engine status, tiles and codes', (tester) async {
    await pumpApp(tester);
    expect(find.text('Steel Design Pro'), findsOneWidget);
    expect(find.text('Engine online · v0.1.0'), findsOneWidget);
    expect(find.text('Codes: AISC 360-22 + ASCE 7-22'), findsOneWidget);
    for (final label in [
      'New Project',
      'Open Project',
      'Structural Templates',
      'Section Database',
      'Load Calculator',
      'Structural Analysis',
      'Steel Design',
      'Connection Design',
      'Drawings',
      'Reports',
      'Settings',
    ]) {
      expect(find.text(label), findsOneWidget, reason: label);
    }
    expect(find.text('No projects yet'), findsOneWidget);
  });

  testWidgets('engine offline is shown, not hidden', (tester) async {
    await pumpApp(tester, api: FakeApiClient(online: false));
    expect(find.text('Engine offline'), findsOneWidget);
  });

  testWidgets('module tiles ask for a project, then open its screen', (
    tester,
  ) async {
    final api = FakeApiClient();
    await pumpApp(tester, api: api);
    await tester.tap(find.byKey(const Key('tile-drawings')));
    await tester.pumpAndSettle();
    expect(find.text('Create or open a project first'), findsOneWidget);

    final env = await api.createProject(NewProjectRequest(name: 'Shed'));
    await pumpApp(tester, api: api);
    await tester.tap(find.byKey(const Key('tile-drawings')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('project-picker')), findsOneWidget);
    await tester.tap(find.byKey(Key('pick-${env.document.id}')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('btn-export-set')), findsOneWidget);
    expect(find.text('Not implemented yet'), findsNothing);
  });

  testWidgets('new project: validation, create, then edit and save', (
    tester,
  ) async {
    final api = await pumpApp(tester);
    await tester.tap(find.byKey(const Key('tile-new')));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('btn-create')));
    await tester.pumpAndSettle();
    expect(find.text('Required'), findsOneWidget);
    expect(api.lastCreate, isNull);

    await tester.enterText(
      find.byKey(const Key('field-name')),
      '  Gable warehouse  ',
    );
    await tester.tap(find.text('ASD'));
    await tester.tap(find.byKey(const Key('btn-create')));
    await tester.pumpAndSettle();
    expect(api.lastCreate!.name, 'Gable warehouse');
    expect(api.lastCreate!.method, 'ASD');
    expect(find.text('Workflow'), findsOneWidget);
    expect(find.text('Planned for Phase 8'), findsNothing);
    expect(find.text('Structural model'), findsOneWidget);

    await tester.enterText(
      find.byKey(const Key('field-name')),
      'Gable warehouse rev',
    );
    await tester.ensureVisible(find.byKey(const Key('btn-save')));
    await tester.tap(find.byKey(const Key('btn-save')));
    await tester.pumpAndSettle();
    expect(api.store.values.single.document.name, 'Gable warehouse rev');
    expect(api.store.values.single.version, 2);
  });

  testWidgets('Arabic interface is right-to-left', (tester) async {
    await pumpApp(tester, settings: const AppSettings(languageCode: 'ar'));
    expect(find.text('ستيل ديزاين برو'), findsOneWidget);
    expect(find.text('مشروع جديد'), findsOneWidget);
    final dir = Directionality.of(tester.element(find.text('مشروع جديد')));
    expect(dir, TextDirection.rtl);
  });
}
