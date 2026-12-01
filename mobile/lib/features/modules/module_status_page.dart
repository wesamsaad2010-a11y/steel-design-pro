import 'package:material_ui/material_ui.dart';

import '../../app/theme.dart';
import '../../core/widgets/engine_status.dart';
import '../../l10n/app_localizations.dart';
import 'module_catalog.dart';

/// Shown for every module that is not implemented yet. It states the status
/// explicitly instead of showing a mock screen.
class ModuleStatusPage extends StatelessWidget {
  const ModuleStatusPage({super.key, required this.moduleKey});

  final String moduleKey;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final entry = moduleByKey(moduleKey);
    return Scaffold(
      appBar: AppBar(title: Text(entry?.label(t) ?? moduleKey)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(
                        Icons.block,
                        color: StatusColors.notImplemented,
                      ),
                      const SizedBox(width: 8),
                      Text(
                        t.notImplemented,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Text(t.notImplementedBody),
                  if (entry != null) ...[
                    const SizedBox(height: 12),
                    NotImplementedChip(phase: entry.phase),
                  ],
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
