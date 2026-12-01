import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shared_preferences_platform_interface/in_memory_shared_preferences_async.dart';
import 'package:shared_preferences_platform_interface/shared_preferences_async_platform_interface.dart';
import 'package:steel_design_pro/core/api_client.dart';
import 'package:steel_design_pro/data/local_store.dart';
import 'package:steel_design_pro/data/models.dart';
import 'package:steel_design_pro/data/project_repository.dart';

import '../support/fakes.dart';

void main() {
  late FakeApiClient api;
  late ProjectRepository repo;

  setUp(() {
    SharedPreferencesAsyncPlatform.instance =
        InMemorySharedPreferencesAsync.empty();
    api = FakeApiClient();
    repo = ProjectRepository(api, LocalProjectStore(SharedPreferencesAsync()));
  });

  test(
    'created projects stay readable offline from the device cache',
    () async {
      final env = await repo.create(NewProjectRequest(name: 'Hangar'));
      api.online = false;
      final list = await repo.list();
      expect(list.fromCache, isTrue);
      expect(list.value.single.name, 'Hangar');
      final loaded = await repo.get(env.document.id);
      expect(loaded.fromCache, isTrue);
      expect(loaded.value.document.name, 'Hangar');
    },
  );

  test('offline load of an uncached project fails visibly', () async {
    api.online = false;
    expect(() => repo.get('missing'), throwsA(isA<ApiException>()));
  });

  test('server errors are not masked by the cache', () async {
    final env = await repo.create(NewProjectRequest(name: 'A'));
    await repo.save(env.document, expectedVersion: 1);
    expect(
      () => repo.save(env.document, expectedVersion: 1),
      throwsA(
        isA<ApiException>().having((e) => e.isConflict, 'conflict', isTrue),
      ),
    );
  });
}
