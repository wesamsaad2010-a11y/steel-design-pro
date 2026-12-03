import 'package:material_ui/material_ui.dart';

import '../../app/theme.dart';
import '../../data/structural.dart';
import '../../l10n/app_localizations.dart';

/// Model check results grouped by issue type. Errors first; nothing hidden.
class IssueList extends StatelessWidget {
  const IssueList({super.key, required this.issues, this.onAssign});

  final List<ModelIssue> issues;

  /// Opens Sections and materials. Null in the geometry preview, where the
  /// model must be saved first.
  final VoidCallback? onAssign;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    if (issues.isEmpty) {
      return ListTile(
        key: const Key('issues-none'),
        leading: const Icon(Icons.check_circle, color: StatusColors.pass),
        title: Text(t.modelCheckPassed),
      );
    }
    final groups = <String, List<ModelIssue>>{};
    for (final i in issues) {
      groups.putIfAbsent(i.code, () => []).add(i);
    }
    final ordered = groups.entries.toList()
      ..sort((a, b) {
        final ea = a.value.first.isError ? 0 : 1,
            eb = b.value.first.isError ? 0 : 1;
        return ea != eb ? ea - eb : a.key.compareTo(b.key);
      });
    final errors = issues.where((i) => i.isError).length;
    final unassigned = groups['section_unassigned']?.length ?? 0;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (unassigned > 0)
          Card(
            key: const Key('sections-next-step'),
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.info_outline),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          t.sectionsNextStep(unassigned),
                          style: Theme.of(context).textTheme.titleSmall,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    onAssign == null
                        ? t.sectionsNextStepPreview
                        : t.sectionsNextStepModel,
                  ),
                  if (onAssign != null) ...[
                    const SizedBox(height: 8),
                    FilledButton.icon(
                      key: const Key('btn-assign-now'),
                      onPressed: onAssign,
                      icon: const Icon(Icons.table_chart_outlined),
                      label: Text(t.assignSectionsNow),
                    ),
                  ],
                ],
              ),
            ),
          ),
        Text(
          t.modelCheckSummary(errors, issues.length - errors),
          key: const Key('issues-summary'),
          style: Theme.of(context).textTheme.titleSmall,
        ),
        for (final g in ordered)
          ExpansionTile(
            key: Key('issue-${g.key}'),
            tilePadding: EdgeInsets.zero,
            leading: Icon(
              g.value.first.isError ? Icons.error : Icons.warning_amber,
              color: g.value.first.isError
                  ? StatusColors.fail
                  : StatusColors.warning,
            ),
            title: Text(
              '${g.value.first.message}${g.value.length > 1 ? ' …' : ''}',
            ),
            subtitle: Text(t.issueCount(g.key, g.value.length)),
            children: [
              for (final i in g.value.take(50))
                ListTile(dense: true, title: Text(i.message)),
              if (g.value.length > 50)
                ListTile(
                  dense: true,
                  title: Text(t.andMore(g.value.length - 50)),
                ),
            ],
          ),
      ],
    );
  }
}
