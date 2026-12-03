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

void main() {
  testWidgets('generates the report, saves the PDF and shows the result', (
    tester,
  ) async {
    final api = FakeApiClient();
    await api.createProject(NewProjectRequest(name: 'Shed'));
    await pumpApp(tester, api: api);
    await _tap(tester, 'tile-open');
    await tester.tap(find.text('Shed'));
    await tester.pumpAndSettle();
    await _tap(tester, 'open-reports');
    expect(
      find.textContaining('not checked, approved or stamped'),
      findsOneWidget,
    );

    await _tap(tester, 'report-drawings'); // without the drawings
    await _tap(tester, 'btn-generate-report');
    expect(api.reportRequests, [false]);
    expect(api.savedFiles.last.$1, 'Shed_RevA_report.pdf');
    expect(api.savedFiles.last.$3, 'application/pdf');
    // failures are shown, not hidden
    expect(find.byKey(const Key('report-status')), findsOneWidget);
    expect(find.text('Some items fail: see the report'), findsOneWidget);
    expect(find.textContaining('24 pages'), findsOneWidget);
    expect(find.textContaining('1.957'), findsOneWidget);

    await _tap(tester, 'btn-save-report');
    expect(api.savedFiles.length, 2);
  });
}
