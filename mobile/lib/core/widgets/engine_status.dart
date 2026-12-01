import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../l10n/app_localizations.dart';

/// Shows whether the calculation engine is reachable and which code editions
/// it implements. Never hidden: engineers must know where numbers come from.
class EngineStatusCard extends ConsumerWidget {
  const EngineStatusCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final health = ref.watch(engineHealthProvider);
    final (
      Color color,
      IconData icon,
      String title,
      String? subtitle,
    ) = health.when(
      data: (h) => (
        StatusColors.pass,
        Icons.check_circle,
        t.serverOnline(h.engineVersion),
        t.codesInUse(h.codeSets.join(', ')),
      ),
      error: (e, _) =>
          (StatusColors.fail, Icons.cloud_off, t.serverOffline, e.toString()),
      loading: () => (
        StatusColors.notImplemented,
        Icons.hourglass_empty,
        t.serverChecking,
        null,
      ),
    );
    return Card(
      child: ListTile(
        key: const Key('engine-status'),
        leading: Icon(icon, color: color),
        title: Text(title),
        subtitle: subtitle == null ? null : Text(subtitle),
        trailing: IconButton(
          tooltip: t.retry,
          icon: const Icon(Icons.refresh),
          onPressed: () => ref.invalidate(engineHealthProvider),
        ),
      ),
    );
  }
}

class NotImplementedChip extends StatelessWidget {
  const NotImplementedChip({super.key, required this.phase});

  final int phase;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Chip(
      visualDensity: VisualDensity.compact,
      avatar: const Icon(
        Icons.block,
        size: 16,
        color: StatusColors.notImplemented,
      ),
      label: Text(t.plannedForPhase(phase)),
    );
  }
}
