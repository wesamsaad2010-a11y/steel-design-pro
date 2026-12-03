import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/api_client.dart';
import '../data/local_store.dart';
import '../data/models.dart';
import '../data/structural.dart';
import '../data/project_repository.dart';
import 'settings.dart';

final apiClientProvider = Provider<ApiClient>(
  (ref) => ApiClient(
    baseUrl: ref.watch(settingsProvider.select((s) => s.serverUrl)),
  ),
);

/// Saves [bytes] as a user-chosen file (a download on the web); returns
/// whether it was saved.
typedef FileSaver = Future<bool> Function(
  String fileName,
  Uint8List bytes,
  String mimeType,
);

final fileSaverProvider = Provider<FileSaver>(
  (ref) =>
      (name, bytes, mime) async =>
          await FilePicker.saveFile(
            fileName: name,
            bytes: bytes,
            mimeType: mime,
          ) !=
          null,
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

final sectionFamiliesProvider = FutureProvider<List<SectionFamily>>(
  (ref) => ref.watch(apiClientProvider).sectionFamilies(),
);

final materialsProvider = FutureProvider<List<MaterialInfo>>(
  (ref) => ref.watch(apiClientProvider).materials(),
);

/// Engine model check for a project at a given saved version.
final modelCheckProvider = FutureProvider.autoDispose
    .family<List<ModelIssue>, (String, int)>((ref, key) async {
      final env = (await ref.watch(projectProvider(key.$1).future)).value;
      return ref.watch(apiClientProvider).checkModel(env.document.model.json);
    });
