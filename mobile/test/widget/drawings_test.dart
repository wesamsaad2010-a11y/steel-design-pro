import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:steel_design_pro/data/models.dart';

import '../support/fakes.dart';
import '../support/harness.dart';

Future<void> _tap(WidgetTester tester, String key) async {
  await tester.ensureVisible(find.byKey(Key(key)));
  await tester.tap(find.byKey(Key(key)));
  await tester.pumpAndSettle();
}

Future<FakeApiClient> _open(WidgetTester tester) async {
  final api = FakeApiClient();
  await api.createProject(NewProjectRequest(name: 'Shed'));
  await pumpApp(tester, api: api);
  await _tap(tester, 'tile-open');
  await tester.tap(find.text('Shed'));
  await tester.pumpAndSettle();
  await _tap(tester, 'open-drawings');
  return api;
}

void main() {
  testWidgets('lists drawings, previews the first and explains the rest', (
    tester,
  ) async {
    final api = await _open(tester);
    expect(find.byKey(const Key('drawing-GA-01')), findsOneWidget);
    expect(api.renderRequests.first, ('GA-01', 'png', 0));
    expect(find.byKey(const Key('drawing-preview')), findsOneWidget);
    // no base plate saved: the detail is listed with its reason
    expect(find.byKey(const Key('drawing-reason-CD-01')), findsOneWidget);
    expect(find.textContaining('No saved design'), findsOneWidget);
  });

  testWidgets('multi-sheet schedule and exports', (tester) async {
    final api = await _open(tester);
    await _tap(tester, 'drawing-GA-05');
    expect(api.renderRequests.last, ('GA-05', 'png', 0));
    expect(find.text('Sheet 1 of 2'), findsOneWidget);
    await _tap(tester, 'sheet-next');
    expect(api.renderRequests.last, ('GA-05', 'png', 1));
    await _tap(tester, 'btn-export-dxf');
    expect(api.renderRequests.last, ('GA-05', 'dxf', 1));
    expect(api.savedFiles.last.$1, 'Shed_GA-05.dxf');
    expect(api.savedFiles.last.$3, 'image/vnd.dxf');
    await _tap(tester, 'btn-export-pdf');
    expect(api.renderRequests.last, ('GA-05', 'pdf', 0));
    await _tap(tester, 'btn-export-set');
    expect(api.renderRequests.last, ('ALL', 'pdf', 0));
    expect(api.savedFiles.last.$3, 'application/pdf');
  });
}
