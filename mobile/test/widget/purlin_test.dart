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

Future<(FakeApiClient, String)> _openPurlins(WidgetTester tester) async {
  final api = FakeApiClient();
  final env = await api.createProject(NewProjectRequest(name: 'Shed'));
  await pumpApp(tester, api: api);
  await _tap(tester, 'tile-open');
  await tester.tap(find.text('Shed'));
  await tester.pumpAndSettle();
  await _tap(tester, 'open-purlins');
  return (api, env.document.id);
}

String _text(WidgetTester tester, String key) =>
    tester.widget<TextFormField>(find.byKey(Key(key))).controller!.text;

void main() {
  testWidgets('purlin defaults, wind helper, check and save', (tester) async {
    final (api, id) = await _openPurlins(tester);
    expect(find.byKey(const Key('purlin-scope')), findsOneWidget);
    expect(_text(tester, 'purlin-D'), '200');
    expect(_text(tester, 'purlin-span'), '6');

    // wind helper: Chapter 30 pressures, pick zone 2
    await _tap(tester, 'btn-wind-cc');
    await tester.enterText(find.byKey(const Key('wind-cc-v')), '45');
    await tester.enterText(find.byKey(const Key('wind-cc-eave')), '7');
    await tester.enterText(find.byKey(const Key('wind-cc-ridge')), '8.2');
    await _tap(tester, 'btn-wind-cc-calc');
    final req = api.windCCRequests.single;
    expect(req['surface'], 'roof');
    expect(req['eave_height'], 7000.0);
    expect(req['span'], 6000.0);
    expect(req['spacing'], 1500.0);
    await _tap(tester, 'wind-cc-zone-2');
    expect(_text(tester, 'purlin-wind_in_kpa'), '0.77');
    expect(double.parse(_text(tester, 'purlin-wind_out_kpa')), lessThan(0));

    // a positive suction is rejected
    await tester.enterText(find.byKey(const Key('purlin-wind_out_kpa')), '1');
    await _tap(tester, 'btn-run-purlin');
    expect(api.purlinRequests, isEmpty);
    await tester.enterText(
      find.byKey(const Key('purlin-wind_out_kpa')),
      '-1.85',
    );

    expect(_text(tester, 'purlin-wind_factor'), '1');
    await tester.enterText(find.byKey(const Key('purlin-wind_factor')), '1.2');
    await _tap(tester, 'btn-run-purlin');
    expect(api.purlinRequests, isEmpty);
    await tester.enterText(find.byKey(const Key('purlin-wind_factor')), '0.7');
    await _tap(tester, 'btn-run-purlin');
    final body = api.purlinRequests.single;
    expect(body['member'], 'purlin');
    expect(body['section'], containsPair('kind', 'cf_lipped_z'));
    expect(body['wind_out_kpa'], -1.85);
    expect(body['method'], 'LRFD');
    expect(body['wind_factor'], 0.7);
    expect(find.byKey(const Key('purlin-result')), findsOneWidget);
    expect(find.textContaining('FAIL · 1.230'), findsOneWidget);
    expect(find.byKey(const Key('purlin-buckling')), findsOneWidget);

    await _tap(tester, 'btn-save-purlin');
    final saved = (await api.getProject(id)).document.purlins['roof'] as Map;
    expect(saved['wind_out_kpa'], -1.85);
    expect(saved['wind_factor'], 0.7);
    expect((saved['wind'] as Map)['zone'], '2');
    expect((saved['wind'] as Map)['v'], 45.0);
  });

  testWidgets('wall girts use Figure 30.3-1 and no roof live load', (
    tester,
  ) async {
    final (api, _) = await _openPurlins(tester);
    await _tap(tester, 'purlin-wall');
    expect(find.byKey(const Key('purlin-live_kpa')), findsNothing);
    expect(find.byKey(const Key('purlin-slope_deg')), findsNothing);
    await _tap(tester, 'btn-run-purlin');
    final body = api.purlinRequests.single;
    expect(body['member'], 'girt');
    expect(body['live_kpa'], 0.0);
    expect(body['section'], containsPair('kind', 'cf_lipped_c'));
  });
}
