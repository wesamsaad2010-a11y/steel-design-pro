import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/api_client.dart';
import '../data/local_store.dart';
import '../data/models.dart';
import '../data/project_repository.dart';
import 'settings.dart';

final apiClientProvider = Provider<ApiClient>(
  (ref) => ApiClient(
    baseUrl: ref.watch(settingsProvider.select((s) => s.serverUrl)),
  ),
);

final projectRepositoryProvider = Provider<ProjectRepository>(
  (ref) => ProjectRepository(
    ref.watch(apiClientProvider),
    LocalProjectStore(ref.watch(sharedPreferencesProvider)),
  ),
);

final engineHealthProvider = FutureProvider<EngineHealth>(
  (ref) => ref.watch(apiClientProvider).health(),
);

class ShowArchived extends Notifier<bool> {
  @override
  bool build() => false;
  void set(bool value) => state = value;
}

final showArchivedProvider = NotifierProvider<ShowArchived, bool>(
  ShowArchived.new,
);

final projectListProvider = FutureProvider<Loaded<List<ProjectSummary>>>((ref) {
  return ref
      .watch(projectRepositoryProvider)
      .list(includeArchived: ref.watch(showArchivedProvider));
});

final projectProvider = FutureProvider.family<Loaded<ProjectEnvelope>, String>(
  (ref, id) => ref.watch(projectRepositoryProvider).get(id),
);
