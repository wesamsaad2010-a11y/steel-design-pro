import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/widgets/feedback.dart';
import '../../data/models.dart';
import '../../data/reports.dart';
import '../../l10n/app_localizations.dart';

/// Phase 8: the structural calculation report (PDF). The engine re-runs the
/// analysis, the member, purlin and connection designs from the saved
/// project and writes every result with its load combination and clause.
class ReportsPage extends ConsumerStatefulWidget {
  const ReportsPage({super.key, required this.projectId});

  final String projectId;

  @override
  ConsumerState<ReportsPage> createState() => _ReportsPageState();
}

class _ReportsPageState extends ConsumerState<ReportsPage> {
  bool _drawings = true;
  bool _busy = false;
  ReportFile? _last;
  String? _error;

  Future<void> _generate(ProjectDocument doc) async {
    final t = AppLocalizations.of(context);
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await ref
          .read(apiClientProvider)
          .generateReport(doc.json, includeDrawings: _drawings);
      if (!mounted) return;
      setState(() => _last = r);
      final saved = await ref.read(fileSaverProvider)(
        r.fileName,
        r.bytes,
        'application/pdf',
      );
      if (saved && mounted) showMessage(context, t.drawingSaved(r.fileName));
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Color _color(String status) => switch (status) {
    'PASS' => StatusColors.pass,
    'FAIL' => StatusColors.fail,
    _ => StatusColors.warning,
  };

  String _statusText(AppLocalizations t, String status) => switch (status) {
    'PASS' => t.reportStatusPass,
    'FAIL' => t.reportStatusFail,
    'NOT_VALIDATED' => t.reportStatusNotValidated,
    _ => t.reportStatusIncomplete,
  };

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final project = ref.watch(projectProvider(widget.projectId));
    return Scaffold(
      appBar: AppBar(title: Text(t.reports)),
      body: project.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text(t.errorPrefix(e.toString()))),
        data: (loaded) {
          final doc = loaded.value.document;
          final last = _last;
          return Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  Text(t.reportIntro),
                  const SizedBox(height: 12),
                  Text(t.reportContents, style: theme.textTheme.titleSmall),
                  const SizedBox(height: 4),
                  Text(t.reportContentsList, style: theme.textTheme.bodySmall),
                  const SizedBox(height: 12),
                  SwitchListTile(
                    key: const Key('report-drawings'),
                    contentPadding: EdgeInsets.zero,
                    title: Text(t.reportIncludeDrawings),
                    subtitle: Text(t.reportIncludeDrawingsHelp),
                    value: _drawings,
                    onChanged: _busy
                        ? null
                        : (v) => setState(() => _drawings = v),
                  ),
                  const SizedBox(height: 8),
                  Align(
                    alignment: AlignmentDirectional.centerStart,
                    child: FilledButton.icon(
                      key: const Key('btn-generate-report'),
                      onPressed: _busy ? null : () => _generate(doc),
                      icon: _busy
                          ? const SizedBox.square(
                              dimension: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.picture_as_pdf_outlined),
                      label: Text(
                        _busy ? t.reportGenerating : t.reportGenerate,
                      ),
                    ),
                  ),
                  if (_error != null) ...[
                    const SizedBox(height: 12),
                    Text(
                      t.errorPrefix(_error!),
                      key: const Key('report-error'),
                      style: const TextStyle(color: StatusColors.fail),
                    ),
                  ],
                  if (last != null) ...[
                    const SizedBox(height: 16),
                    Card(
                      key: const Key('report-result'),
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Icon(
                                  last.status == 'PASS'
                                      ? Icons.check_circle
                                      : Icons.error_outline,
                                  color: _color(last.status),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(
                                    _statusText(t, last.status),
                                    key: const Key('report-status'),
                                    style: theme.textTheme.titleMedium
                                        ?.copyWith(color: _color(last.status)),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 8),
                            Text(last.fileName),
                            Text(
                              t.reportFacts(
                                last.pages,
                                last.items,
                                last.fails,
                                last.maxRatio?.toStringAsFixed(3) ?? '-',
                              ),
                            ),
                            const SizedBox(height: 8),
                            OutlinedButton.icon(
                              key: const Key('btn-save-report'),
                              onPressed: () async {
                                final ok = await ref.read(fileSaverProvider)(
                                  last.fileName,
                                  last.bytes,
                                  'application/pdf',
                                );
                                if (ok && context.mounted) {
                                  showMessage(
                                    context,
                                    t.drawingSaved(last.fileName),
                                  );
                                }
                              },
                              icon: const Icon(Icons.download),
                              label: Text(t.reportSaveAgain),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                  const SizedBox(height: 16),
                  Text(
                    t.reportReviewNote,
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: StatusColors.warning,
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}
