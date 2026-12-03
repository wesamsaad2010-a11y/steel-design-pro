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

Future<(FakeApiClient, String)> _open(WidgetTester tester) async {
  final api = FakeApiClient();
  final env = await api.createProject(NewProjectRequest(name: 'Shed'));
  await pumpApp(tester, api: api);
  await _tap(tester, 'tile-open');
  await tester.tap(find.text('Shed'));
  await tester.pumpAndSettle();
  await _tap(tester, 'open-connections');
  return (api, env.document.id);
}

void main() {
  testWidgets('shear tab: defaults, units, check and save', (tester) async {
    final (api, id) = await _open(tester);
    final shear = tester.widget<TextFormField>(
      find.byKey(const Key('conn-shear')),
    );
    expect(shear.controller!.text, '100'); // kN
    await tester.enterText(find.byKey(const Key('conn-shear')), '150');
    await tester.enterText(find.byKey(const Key('conn-bolts')), '0');
    await _tap(tester, 'btn-run-connection');
    expect(api.connectionRequests, isEmpty); // invalid bolt count
    await tester.enterText(find.byKey(const Key('conn-bolts')), '4');
    await _tap(tester, 'btn-run-connection');
    final (type, body) = api.connectionRequests.single;
    expect(type, 'shear-tab');
    expect(body['shear'], 150e3);
    expect(body['bolts'], 4);
    expect(body['bolt'], 'M20');
    expect(body['method'], 'LRFD');
    expect(find.byKey(const Key('conn-result')), findsOneWidget);
    expect(find.textContaining('PASS · 0.620'), findsOneWidget);

    await _tap(tester, 'btn-save-connection');
    final saved =
        (await api.getProject(id)).document.connections['shear_tab'] as Map;
    expect(saved['shear'], 150e3);
    expect(saved['bolts'], 4);
  });

  testWidgets('base plate shows what is not checked', (tester) async {
    final (api, _) = await _open(tester);
    await _tap(tester, 'conn-type-base_plate');
    expect(find.byKey(const Key('conn-scope')), findsOneWidget);
    await _tap(tester, 'btn-run-connection');
    final (type, body) = api.connectionRequests.single;
    expect(type, 'base-plate');
    expect(body['rod_grade'], 'F1554-36');
    expect(body['embedment'], 300.0);
    expect(body['cracked'], true);
    expect(find.textContaining('INCOMPLETE · 0.620'), findsOneWidget);
    expect(find.byKey(const Key('conn-not-checked')), findsOneWidget);
  });

  testWidgets('gusset sends shear planes as a number', (tester) async {
    final (api, _) = await _open(tester);
    await _tap(tester, 'conn-type-gusset');
    await _tap(tester, 'btn-run-connection');
    final (type, body) = api.connectionRequests.single;
    expect(type, 'gusset');
    expect(body['shear_planes'], 1);
    expect(body['tension'], 300e3);
  });

  testWidgets('end plate: moment in kN·m, splice toggle sent as support', (
    tester,
  ) async {
    final (api, _) = await _open(tester);
    await _tap(tester, 'conn-type-end_plate');
    expect(find.byKey(const Key('conn-scope')), findsOneWidget);
    final moment = tester.widget<TextFormField>(
      find.byKey(const Key('conn-moment')),
    );
    expect(moment.controller!.text, '250');
    await _tap(tester, 'btn-run-connection');
    var (type, body) = api.connectionRequests.single;
    expect(type, 'end-plate');
    expect(body['moment'], 250e6);
    expect(body['support'], 'column');
    expect(body.containsKey('splice'), isFalse);
    expect(body['configuration'], '4E');
    await _tap(tester, 'conn-splice');
    await _tap(tester, 'btn-run-connection');
    (type, body) = api.connectionRequests.last;
    expect(body['support'], 'splice');
  });
}
