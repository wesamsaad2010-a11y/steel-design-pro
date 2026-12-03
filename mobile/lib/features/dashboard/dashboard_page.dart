import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/widgets/engine_status.dart';
import '../../core/widgets/feedback.dart';
import '../../l10n/app_localizations.dart';
import '../modules/module_catalog.dart';
import '../projects/project_actions.dart';

class DashboardPage extends ConsumerWidget {
  const DashboardPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final width = MediaQuery.sizeOf(context).width;
    final columns = width >= 1000
        ? 6
        : width >= 700
        ? 4
        : width >= 340
        ? 3
        : 2;

    final tiles = <Widget>[
      _Tile(
        key: const Key('tile-new'),
        icon: Icons.add_box_outlined,
        label: t.newProject,
        onTap: () => context.go('/projects/new'),
      ),
      _Tile(
        key: const Key('tile-open'),
        icon: Icons.folder_open,
        label: t.openProject,
        onTap: () => context.go('/projects'),
      ),
      _Tile(
        icon: Icons.file_upload_outlined,
        label: t.import,
        onTap: () => importProjectFlow(context, ref),
      ),
      for (final m in moduleEntries)
        _Tile(
          key: Key('tile-${m.key}'),
          icon: m.icon,
          label: m.label(t),
          disabled: !m.implemented,
          onTap: () => m.projectPath != null
              ? _pickProject(context, ref, m)
              : context.go(m.route ?? '/module/${m.key}'),
        ),
      _Tile(
        key: const Key('tile-settings'),
        icon: Icons.settings_outlined,
        label: t.settings,
        onTap: () => context.go('/settings'),
      ),
    ];

    return Scaffold(
      appBar: AppBar(title: Text(t.appTitle)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const EngineStatusCard(),
          const SizedBox(height: 16),
          GridView.count(
            crossAxisCount: columns,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 8,
            crossAxisSpacing: 8,
            childAspectRatio: 0.95,
            children: tiles,
          ),
          const SizedBox(height: 24),
          Text(
            t.recentProjects,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 8),
          const _RecentProjects(),
        ],
      ),
    );
  }
}

/// Modules that work inside a project: choose the project, then open the
/// module's screen in it.
Future<void> _pickProject(
  BuildContext context,
  WidgetRef ref,
  ModuleEntry m,
) async {
  final t = AppLocalizations.of(context);
  final projects = await ref.read(projectListProvider.future);
  if (!context.mounted) return;
  final list = projects.value.where((p) => !p.archived).toList();
  if (list.isEmpty) {
    showMessage(context, t.createProjectFirst);
    return;
  }
  final id = await showModalBottomSheet<String>(
    context: context,
    builder: (context) => SafeArea(
      child: ListView(
        key: const Key('project-picker'),
        shrinkWrap: true,
        children: [
          ListTile(
            title: Text(
              t.chooseProjectFor(m.label(t)),
              style: Theme.of(context).textTheme.titleMedium,
            ),
          ),
          for (final p in list)
            ListTile(
              key: Key('pick-${p.id}'),
              leading: const Icon(Icons.apartment),
              title: Text(p.name),
              onTap: () => Navigator.of(context).pop(p.id),
            ),
        ],
      ),
    ),
  );
  if (id != null && context.mounted) {
    context.go('/projects/$id/${m.projectPath}');
  }
}

class _Tile extends StatelessWidget {
  const _Tile({
    super.key,
    required this.icon,
    required this.label,
    required this.onTap,
    this.disabled = false,
  });

  final IconData icon;
  final String label;
  final VoidCallback onTap;
  final bool disabled;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final color = disabled ? StatusColors.notImplemented : scheme.primary;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, size: 32, color: color),
              const SizedBox(height: 8),
              Text(
                label,
                textAlign: TextAlign.center,
                maxLines: 2,
                style: Theme.of(context).textTheme.bodySmall,
                overflow: TextOverflow.ellipsis,
              ),
              if (disabled)
                Icon(
                  Icons.lock_clock,
                  size: 14,
                  color: StatusColors.notImplemented,
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RecentProjects extends ConsumerWidget {
  const _RecentProjects();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final projects = ref.watch(projectListProvider);
    return projects.when(
      loading: () => const LinearProgressIndicator(),
      error: (e, _) => Text(t.errorPrefix(e.toString())),
      data: (loaded) {
        if (loaded.value.isEmpty) return Text(t.noProjects);
        return Column(
          children: [
            if (loaded.fromCache) Text(t.offlineCached),
            for (final p in loaded.value.take(5))
              Card(
                child: ListTile(
                  leading: const Icon(Icons.apartment),
                  title: Text(p.name),
                  subtitle: Text(
                    '${t.updated}: ${p.updatedAt.toLocal()}'.split('.').first,
                  ),
                  onTap: () => context.go('/projects/${p.id}'),
                ),
              ),
          ],
        );
      },
    );
  }
}
