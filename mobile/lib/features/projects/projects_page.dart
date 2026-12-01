import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../data/domain_labels.dart';
import '../../l10n/app_localizations.dart';
import 'project_actions.dart';

class ProjectsPage extends ConsumerWidget {
  const ProjectsPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final lang = Localizations.localeOf(context).languageCode;
    final projects = ref.watch(projectListProvider);
    final showArchived = ref.watch(showArchivedProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(t.openProject),
        actions: [
          IconButton(
            tooltip: t.import,
            icon: const Icon(Icons.file_upload_outlined),
            onPressed: () => importProjectFlow(context, ref),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        key: const Key('fab-new'),
        onPressed: () => context.go('/projects/new'),
        icon: const Icon(Icons.add),
        label: Text(t.newProject),
      ),
      body: RefreshIndicator(
        onRefresh: () => ref.refresh(projectListProvider.future),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
          children: [
            SwitchListTile(
              title: Text(t.showArchived),
              value: showArchived,
              onChanged: (v) => ref.read(showArchivedProvider.notifier).set(v),
            ),
            ...projects.when(
              loading: () => [const LinearProgressIndicator()],
              error: (e, _) => [
                ListTile(
                  leading: const Icon(Icons.error_outline),
                  title: Text(t.errorPrefix(e.toString())),
                  trailing: TextButton(
                    onPressed: () => ref.invalidate(projectListProvider),
                    child: Text(t.retry),
                  ),
                ),
              ],
              data: (loaded) => [
                if (loaded.fromCache)
                  ListTile(
                    leading: const Icon(Icons.cloud_off),
                    title: Text(t.offlineCached),
                  ),
                if (loaded.value.isEmpty) ListTile(title: Text(t.noProjects)),
                for (final p in loaded.value)
                  Card(
                    child: ListTile(
                      key: Key('project-${p.id}'),
                      leading: Icon(
                        p.archived ? Icons.archive_outlined : Icons.apartment,
                      ),
                      title: Text(p.name),
                      subtitle: Text(
                        '${buildingTypeLabel(p.buildingType, lang)}\n'
                        '${t.updated}: ${p.updatedAt.toLocal().toString().split('.').first}',
                      ),
                      isThreeLine: true,
                      onTap: () => context.go('/projects/${p.id}'),
                      trailing: loaded.fromCache
                          ? null
                          : PopupMenuButton<String>(
                              onSelected: (action) => switch (action) {
                                'duplicate' => duplicateProjectFlow(
                                  context,
                                  ref,
                                  p.id,
                                ),
                                'export' => exportProjectFlow(
                                  context,
                                  ref,
                                  p.id,
                                  p.name,
                                ),
                                _ => archiveProjectFlow(
                                  context,
                                  ref,
                                  p.id,
                                  !p.archived,
                                ),
                              },
                              itemBuilder: (_) => [
                                PopupMenuItem(
                                  value: 'duplicate',
                                  child: Text(t.duplicate),
                                ),
                                PopupMenuItem(
                                  value: 'export',
                                  child: Text(t.export),
                                ),
                                PopupMenuItem(
                                  value: 'archive',
                                  child: Text(
                                    p.archived ? t.unarchive : t.archive,
                                  ),
                                ),
                              ],
                            ),
                    ),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
