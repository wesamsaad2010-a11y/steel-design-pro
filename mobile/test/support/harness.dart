import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shared_preferences_platform_interface/in_memory_shared_preferences_async.dart';
import 'package:shared_preferences_platform_interface/shared_preferences_async_platform_interface.dart';
import 'package:steel_design_pro/app/app.dart';
import 'package:steel_design_pro/app/providers.dart';
import 'package:steel_design_pro/app/settings.dart';

import 'fakes.dart';

Future<FakeApiClient> pumpApp(
  WidgetTester tester, {
  FakeApiClient? api,
  AppSettings settings = const AppSettings(),
}) async {
  SharedPreferencesAsyncPlatform.instance =
      InMemorySharedPreferencesAsync.empty();
  final fake = api ?? FakeApiClient();
  tester.view.physicalSize = const Size(1200, 2400);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      retry: (_, _) => null,
      overrides: [
        sharedPreferencesProvider.overrideWithValue(SharedPreferencesAsync()),
        initialSettingsProvider.overrideWithValue(settings),
        apiClientProvider.overrideWithValue(fake),
        fileSaverProvider.overrideWithValue(fake.saveFile),
      ],
      child: const SteelDesignProApp(),
    ),
  );
  await tester.pumpAndSettle();
  return fake;
}
