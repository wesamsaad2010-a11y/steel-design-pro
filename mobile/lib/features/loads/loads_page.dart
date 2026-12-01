import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/units.dart';
import '../../core/widgets/feedback.dart';
import '../../data/models.dart';
import '../../data/structural.dart';
import '../../l10n/app_localizations.dart';
import '../model/model_edits.dart';
import '../model/model_view.dart';
import 'load_forms.dart';

class _Shown extends Notifier<String?> {
  @override
  String? build() => null;
  void set(String? id) => state = id;
}

/// Load case drawn on the model. Kept outside the view's state because the
/// view is rebuilt after every save.
final _shownProvider = NotifierProvider.autoDispose<_Shown, String?>(
  _Shown.new,
);

/// Load cases and ASCE 7-22 load combinations of a project.
class LoadsPage extends ConsumerWidget {
  const LoadsPage({super.key, required this.projectId});

  final String projectId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final project = ref.watch(projectProvider(projectId));
    return project.when(
      loading: () => Scaffold(
        appBar: AppBar(title: Text(t.loads)),
        body: const Center(child: CircularProgressIndicator()),
      ),
      error: (e, _) => Scaffold(
        appBar: AppBar(title: Text(t.loads)),
        body: Center(child: Text(t.errorPrefix(e.toString()))),
      ),
      data: (loaded) => _LoadsView(
        key: ValueKey(loaded.value.version),
        envelope: loaded.value,
        readOnly: loaded.fromCache,
      ),
    );
  }
}

class _LoadsView extends ConsumerStatefulWidget {
  const _LoadsView({super.key, required this.envelope, required this.readOnly});

  final ProjectEnvelope envelope;
  final bool readOnly;

  @override
  ConsumerState<_LoadsView> createState() => _LoadsViewState();
}

class _LoadsViewState extends ConsumerState<_LoadsView> {
  bool _busy = false;

  ProjectDocument get _doc => widget.envelope.document;

  Future<void> _save(Map<String, dynamic> model, String message) async {
    final t = AppLocalizations.of(context);
    setState(() => _busy = true);
    try {
      await ref
          .read(projectRepositoryProvider)
          .save(
            _doc.withModel(model),
            expectedVersion: widget.envelope.version,
          );
      ref.invalidate(projectProvider(_doc.id));
      if (mounted) showMessage(context, message);
    } on ApiException catch (e) {
      if (mounted) {
        showMessage(
          context,
          e.isConflict ? t.conflict : t.errorPrefix(e.message),
          error: true,
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _add(LoadGenerator generator) async {
    final t = AppLocalizations.of(context);
    final request = await showLoadForm(context, generator, _doc);
    if (request == null || !mounted) return;
    if (generator.many) return _addMany(request);
    setState(() => _busy = true);
    try {
      final body = {'model': _doc.model.json, ...request.body};
      final loadCase = await ref
          .read(apiClientProvider)
          .generateLoadCase(request.endpoint, body);
      final existing = _doc.model.loadCases.any((c) => c.id == loadCase['id']);
      if (mounted) setState(() => _busy = false);
      if (existing && mounted) {
        final ok = await confirm(
          context,
          t.replaceLoadCaseTitle(loadCase['id'] as String),
          t.replaceLoadCaseBody,
          t.replace,
        );
        if (!ok) return;
      }
      await _save(upsertLoadCase(_doc.model.json, loadCase), t.loadCaseSaved);
      ref.read(_shownProvider.notifier).set(loadCase['id'] as String);
    } on ApiException catch (e) {
      if (mounted) showMessage(context, t.errorPrefix(e.message), error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  static bool _isWind(Map<String, dynamic> c) => const {
    'wind_low_rise',
    'wind_minimum',
  }.contains((c['generated_by'] as Map?)?['generator']);

  Future<void> _addMany(LoadRequest request) async {
    final t = AppLocalizations.of(context);
    setState(() => _busy = true);
    try {
      final body = {'model': _doc.model.json, ...request.body};
      final cases = await ref
          .read(apiClientProvider)
          .generateLoadCases(request.endpoint, body);
      final model = _doc.model.json;
      final ids = {for (final c in cases) c['id']};
      final existing = (model['load_cases'] as List<dynamic>? ?? [])
          .cast<Map<String, dynamic>>()
          .any((c) => _isWind(c) || ids.contains(c['id']));
      if (mounted) setState(() => _busy = false);
      if (existing && mounted) {
        final ok = await confirm(
          context,
          t.replaceWindTitle,
          t.replaceWindBody,
          t.replace,
        );
        if (!ok) return;
      }
      await _save(
        replaceLoadCases(model, cases, _isWind),
        t.windCasesSaved(cases.length),
      );
      if (cases.isNotEmpty) {
        ref.read(_shownProvider.notifier).set(cases.first['id'] as String);
      }
    } on ApiException catch (e) {
      if (mounted) showMessage(context, t.errorPrefix(e.message), error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _delete(LoadCaseView c) async {
    final t = AppLocalizations.of(context);
    final ok = await confirm(
      context,
      t.deleteLoadCaseTitle(c.id),
      t.deleteLoadCaseBody,
      t.delete,
    );
    if (ok) {
      await _save(removeLoadCase(_doc.model.json, c.id), t.loadCaseDeleted);
    }
  }

  Future<void> _combine() async {
    final t = AppLocalizations.of(context);
    final model = _doc.model;
    final seismic = model.loadCases.where((c) => c.type == 'E');
    final opts = await showCombinationForm(
      context,
      hasSeismic: seismic.isNotEmpty,
      hasLive: model.loadCases.any((c) => c.type == 'L'),
    );
    if (opts == null || !mounted) return;
    final sds = seismic.isEmpty ? null : seismic.first.generatedBy?['sds'];
    setState(() => _busy = true);
    try {
      final combos = await ref.read(apiClientProvider).loadCombinations({
        'load_cases': model.json['load_cases'],
        'lrfd': _doc.method == 'LRFD',
        'asd': _doc.method == 'ASD',
        'live_factor_reduced': opts.liveReduced,
        'sds': ?sds,
        'rho': opts.rho,
      });
      await _save(
        setCombinations(model.json, combos),
        t.combinationsSaved(combos.length),
      );
    } on ApiException catch (e) {
      if (mounted) showMessage(context, t.errorPrefix(e.message), error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final model = _doc.model;
    final units = _doc.units;
    final cases = model.loadCases;
    final shownId = ref.watch(_shownProvider);
    final shown = cases.where((c) => c.id == shownId).firstOrNull;
    final enabled = !widget.readOnly && !_busy && !model.isEmpty;
    return Scaffold(
      appBar: AppBar(title: Text(t.loads)),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 960),
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              if (widget.readOnly)
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.cloud_off),
                    title: Text(t.offlineCached),
                  ),
                ),
              if (model.isEmpty)
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.info_outline),
                    title: Text(t.loadsNeedGeometry),
                  ),
                ),
              Text(t.loadsIntro, style: Theme.of(context).textTheme.bodySmall),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final g in LoadGenerator.values)
                    OutlinedButton.icon(
                      key: Key('add-${g.name}'),
                      onPressed: enabled ? () => _add(g) : null,
                      icon: Icon(g.icon),
                      label: Text(g.label(t)),
                    ),
                ],
              ),
              if (_busy) const LinearProgressIndicator(),
              if (shown != null && !model.isEmpty) ...[
                const SizedBox(height: 8),
                Text(
                  t.loadDiagram(shown.id),
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                ModelView(model: model, loadCase: shown, height: 340),
              ],
              const SizedBox(height: 16),
              Text(t.loadCases, style: Theme.of(context).textTheme.titleMedium),
              if (cases.isEmpty) ListTile(title: Text(t.noLoadCases)),
              for (final c in cases)
                Card(
                  key: Key('case-${c.id}'),
                  child: ExpansionTile(
                    leading: Icon(
                      c.validated ? Icons.verified : Icons.report,
                      color: c.validated
                          ? StatusColors.pass
                          : StatusColors.warning,
                    ),
                    title: Text('${c.id} · ${typeLabel(t, c.type)}'),
                    subtitle: Text(
                      [
                        if (c.name.isNotEmpty) c.name,
                        t.loadCounts(c.memberLoads.length, c.nodalLoads.length),
                        if (!c.validated) t.notValidated,
                      ].join(' · '),
                    ),
                    trailing: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        IconButton(
                          tooltip: t.showOnModel,
                          isSelected: shownId == c.id,
                          icon: const Icon(Icons.visibility_outlined),
                          selectedIcon: const Icon(Icons.visibility),
                          onPressed: () => ref
                              .read(_shownProvider.notifier)
                              .set(shownId == c.id ? null : c.id),
                        ),
                        IconButton(
                          key: Key('delete-${c.id}'),
                          tooltip: t.delete,
                          icon: const Icon(Icons.delete_outline),
                          onPressed: enabled ? () => _delete(c) : null,
                        ),
                      ],
                    ),
                    children: [
                      for (final n in c.notes)
                        ListTile(dense: true, title: Text(n)),
                      if (c.generatedBy?['V_N'] != null)
                        ListTile(
                          dense: true,
                          title: Text(
                            'V = ${formatNumber(toDisplayForce((c.generatedBy!['V_N'] as num).toDouble(), units))} ${forceUnit(units)}',
                          ),
                        ),
                    ],
                  ),
                ),
              const SizedBox(height: 16),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      t.combinationsTitle(_doc.method),
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ),
                  FilledButton.tonalIcon(
                    key: const Key('btn-combine'),
                    onPressed: enabled && cases.isNotEmpty ? _combine : null,
                    icon: const Icon(Icons.functions),
                    label: Text(t.generateCombinations),
                  ),
                ],
              ),
              if (model.combinations.isEmpty)
                ListTile(title: Text(t.noCombinations)),
              for (final c in model.combinations)
                ListTile(
                  key: Key('combo-${c.id}'),
                  dense: true,
                  leading: Text(
                    c.id,
                    style: Theme.of(context).textTheme.labelLarge,
                  ),
                  title: Text(c.name),
                  subtitle: Text(
                    [c.clause, if (!c.validated) t.notValidated].join(' · '),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

String typeLabel(AppLocalizations t, String type) => switch (type) {
  'D' => t.typeDead,
  'L' => t.typeLive,
  'Lr' => t.typeRoofLive,
  'S' => t.typeSnow,
  'R' => t.typeRain,
  'W' => t.typeWind,
  'E' => t.typeSeismic,
  _ => type,
};

Future<bool> confirm(
  BuildContext context,
  String title,
  String body,
  String action,
) async =>
    await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: Text(body),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(AppLocalizations.of(context).cancel),
          ),
          FilledButton(
            key: const Key('btn-confirm'),
            onPressed: () => Navigator.pop(context, true),
            child: Text(action),
          ),
        ],
      ),
    ) ??
    false;
