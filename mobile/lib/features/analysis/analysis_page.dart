import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/units.dart';
import '../../data/analysis.dart';
import '../../data/models.dart';
import '../../l10n/app_localizations.dart';
import '../model/model_view.dart';

/// Runs the structural analysis of a project model and shows the results:
/// deformed shape, internal-force diagrams, reactions and checks.
/// Results are computed on demand by the engine and are not saved.
class AnalysisPage extends ConsumerWidget {
  const AnalysisPage({super.key, required this.projectId});

  final String projectId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final project = ref.watch(projectProvider(projectId));
    return Scaffold(
      appBar: AppBar(title: Text(t.analysis)),
      body: project.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text(t.errorPrefix(e.toString()))),
        data: (loaded) => _AnalysisView(
          key: ValueKey(loaded.value.version),
          doc: loaded.value.document,
        ),
      ),
    );
  }
}

class _AnalysisView extends ConsumerStatefulWidget {
  const _AnalysisView({super.key, required this.doc});

  final ProjectDocument doc;

  @override
  ConsumerState<_AnalysisView> createState() => _AnalysisViewState();
}

class _AnalysisViewState extends ConsumerState<_AnalysisView> {
  bool _secondOrder = false;
  bool _busy = false;
  String? _error;
  AnalysisResults? _results;
  String? _setId;
  ResultMode _mode = ResultMode.deformed;
  int? _member;

  ProjectDocument get _doc => widget.doc;
  String get _units => _doc.units;
  bool get _is2d => _doc.model.plane == 'XZ';

  Future<void> _run() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await ref
          .read(apiClientProvider)
          .runAnalysis(_doc.model.json, secondOrder: _secondOrder);
      if (!mounted) return;
      setState(() {
        _results = r;
        if (!r.all.any((s) => s.id == _setId)) {
          _setId = r.all.isEmpty ? null : r.all.first.id;
        }
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  List<ResultMode> get _modes => _is2d
      ? const [
          ResultMode.deformed,
          ResultMode.axial,
          ResultMode.shearZ,
          ResultMode.momentY,
        ]
      : ResultMode.values;

  static const _symbols = {
    ResultMode.axial: 'N',
    ResultMode.shearY: 'Vy',
    ResultMode.shearZ: 'Vz',
    ResultMode.torsion: 'T',
    ResultMode.momentY: 'My',
    ResultMode.momentZ: 'Mz',
  };

  /// Force columns shown in tables (indices into N, Vy, Vz, T, My, Mz).
  List<int> get _columns => _is2d ? const [0, 2, 4] : const [0, 1, 2, 3, 4, 5];

  String _force(double n) =>
      '${formatNumber(toDisplayForce(n, _units))} ${forceUnit(_units)}';

  String _moment(double nmm) =>
      '${formatNumber(toDisplayMoment(nmm, _units))} ${momentUnit(_units)}';

  String _disp(double mm) =>
      '${formatNumber(toDisplayDim(mm, _units))} ${dimUnit(_units)}';

  /// Table value; round-off below 1e-3 N or N·mm is shown as 0.
  String _value(int column, double v) {
    if (v.abs() < 1e-3) return '0';
    return formatNumber(
      column >= 3 ? toDisplayMoment(v, _units) : toDisplayForce(v, _units),
    );
  }

  String _header(int column, List<String> names) =>
      '${names[column]} (${column >= 3 ? momentUnit(_units) : forceUnit(_units)})';

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final model = _doc.model;
    final hasCases = model.loadCases.isNotEmpty;
    final r = _results;
    final set = r?.all.where((s) => s.id == _setId).firstOrNull;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 960),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(t.analysisIntro),
            if (!hasCases)
              Card(
                child: ListTile(
                  key: const Key('analysis-needs-loads'),
                  leading: const Icon(Icons.info_outline),
                  title: Text(t.analysisNeedsLoads),
                ),
              ),
            SwitchListTile(
              key: const Key('switch-second-order'),
              contentPadding: EdgeInsets.zero,
              title: Text(t.secondOrder),
              subtitle: Text(t.secondOrderHelp),
              value: _secondOrder,
              onChanged: _busy ? null : (v) => setState(() => _secondOrder = v),
            ),
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: FilledButton.icon(
                key: const Key('btn-run-analysis'),
                onPressed: _busy || !hasCases ? null : _run,
                icon: const Icon(Icons.play_arrow),
                label: Text(t.runAnalysis),
              ),
            ),
            if (_busy) ...[
              const SizedBox(height: 12),
              const LinearProgressIndicator(),
              const SizedBox(height: 4),
              Text(t.analysisRunning),
            ],
            if (_error != null)
              Card(
                key: const Key('analysis-error'),
                child: ListTile(
                  leading: const Icon(Icons.error, color: StatusColors.fail),
                  title: Text(_error!),
                ),
              ),
            if (r != null && set != null) ..._resultWidgets(context, t, r, set),
          ],
        ),
      ),
    );
  }

  List<Widget> _resultWidgets(
    BuildContext context,
    AppLocalizations t,
    AnalysisResults r,
    ResultSet set,
  ) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final names = const ['N', 'Vy', 'Vz', 'T', 'My', 'Mz'];
    final caseStatus = {
      for (final c in _doc.model.loadCases) c.id: c.validated,
    };
    final used = set.kind == 'case' ? [set.id] : set.factors.keys.toList();
    final unvalidated = [
      for (final id in used)
        if (caseStatus[id] == false) id,
    ];
    final mode = _modes.contains(_mode) ? _mode : ResultMode.deformed;
    final overlay = ResultOverlay(
      results: r,
      set: set,
      mode: mode,
      label: mode == ResultMode.deformed
          ? _disp
          : mode.isMoment
          ? _moment
          : _force,
      positive: scheme.primary,
      negative: StatusColors.fail,
      textColor: scheme.onSurface,
    );
    return [
      const SizedBox(height: 12),
      Card(
        key: const Key('analysis-label'),
        child: ListTile(
          leading: Icon(
            r.validated ? Icons.verified : Icons.report,
            color: r.validated ? StatusColors.pass : StatusColors.warning,
          ),
          title: Text(r.label),
          subtitle: r.validated ? null : Text(t.notValidated),
        ),
      ),
      for (final w in r.warnings)
        ListTile(
          dense: true,
          leading: const Icon(Icons.warning_amber, color: StatusColors.warning),
          title: Text(w),
        ),
      const SizedBox(height: 8),
      DropdownButtonFormField<String>(
        key: const Key('result-set'),
        initialValue: set.id,
        isExpanded: true,
        decoration: InputDecoration(labelText: t.resultSet),
        items: [
          for (final s in r.all)
            DropdownMenuItem(
              value: s.id,
              child: Text(
                [
                  s.kind == 'case' ? t.caseGroup : t.combinationsGroup,
                  s.id,
                  if (s.name.isNotEmpty) s.name,
                ].join(' · '),
                overflow: TextOverflow.ellipsis,
              ),
            ),
        ],
        onChanged: (v) => setState(() => _setId = v),
      ),
      const SizedBox(height: 8),
      Wrap(
        spacing: 6,
        runSpacing: 4,
        children: [
          for (final m in _modes)
            ChoiceChip(
              key: Key('mode-${m.name}'),
              label: Text(
                m == ResultMode.deformed ? t.modeDeformed : _symbols[m]!,
              ),
              selected: m == mode,
              onSelected: (_) => setState(() => _mode = m),
            ),
        ],
      ),
      const SizedBox(height: 8),
      ModelView(
        model: _doc.model,
        height: 420,
        results: overlay,
        selected: _member,
        onSelect: (m) => setState(() => _member = m?.id),
      ),
      Text(t.resultSigns, style: theme.textTheme.bodySmall),
      const SizedBox(height: 8),
      Card(
        key: const Key('analysis-summary'),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                t.maxDisplacementAt(_disp(set.maxDisplacement), set.maxNode),
              ),
              Row(
                children: [
                  Icon(
                    set.equilibrium.ok ? Icons.check_circle : Icons.cancel,
                    size: 18,
                    color: set.equilibrium.ok
                        ? StatusColors.pass
                        : StatusColors.fail,
                  ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      (set.equilibrium.ok
                          ? t.equilibriumOk
                          : t.equilibriumFailed)(
                        set.equilibrium.residualRatio.toStringAsExponential(1),
                      ),
                    ),
                  ),
                ],
              ),
              if (set.secondOrder)
                Text(
                  t.secondOrderInfo(
                    set.iterations ?? 0,
                    (set.amplification ?? 1).toStringAsFixed(3),
                  ),
                ),
              if (unvalidated.isNotEmpty)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(
                        Icons.report,
                        size: 18,
                        color: StatusColors.warning,
                      ),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text(
                          t.resultsUseUnvalidated(unvalidated.join(', ')),
                          key: const Key('results-unvalidated'),
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ),
      ),
      const SizedBox(height: 8),
      Text(t.reactions, style: theme.textTheme.titleMedium),
      SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: DataTable(
          key: const Key('reactions-table'),
          columnSpacing: 18,
          columns: [
            DataColumn(label: Text(t.node)),
            for (final c in _columns)
              DataColumn(
                numeric: true,
                label: Text(
                  _header(c, const ['Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz']),
                ),
              ),
          ],
          rows: [
            for (final e in set.reactions.entries)
              DataRow(
                cells: [
                  DataCell(Text('${e.key}')),
                  for (final c in _columns)
                    DataCell(Text(_value(c, e.value[c]))),
                ],
              ),
          ],
        ),
      ),
      const SizedBox(height: 8),
      if (_member == null || set.forces[_member] == null)
        ListTile(
          leading: const Icon(Icons.touch_app_outlined),
          title: Text(t.tapMemberForValues),
        )
      else ...[
        Text(t.memberValues(_member!), style: theme.textTheme.titleMedium),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: DataTable(
            key: const Key('member-table'),
            columnSpacing: 18,
            columns: [
              DataColumn(
                numeric: true,
                label: Text(t.stationX(lengthUnit(_units))),
              ),
              for (final c in _columns)
                DataColumn(numeric: true, label: Text(_header(c, names))),
            ],
            rows: [
              for (final (k, row) in set.forces[_member]!.indexed)
                DataRow(
                  cells: [
                    DataCell(
                      Text(
                        formatNumber(
                          toDisplayLength(
                            r.members[_member]!.stations[k],
                            _units,
                          ),
                        ),
                      ),
                    ),
                    for (final c in _columns) DataCell(Text(_value(c, row[c]))),
                  ],
                ),
            ],
          ),
        ),
      ],
    ];
  }
}
