import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/units.dart';
import '../../core/widgets/feedback.dart';
import '../../data/design.dart';
import '../../data/models.dart';
import '../../l10n/app_localizations.dart';
import '../model/model_edits.dart';
import '../model/model_labels.dart';
import '../model/model_view.dart';

const _defaultLimits = {
  'vertical_ratio': 180.0,
  'drift_ratio': 100.0,
  'wind_factor': 1.0,
};

/// AISC 360-22 member design: inputs (design lengths per role and
/// serviceability limits), the run, and PASS / FAIL per member with the
/// governing check and every check's clause and values.
class DesignPage extends ConsumerStatefulWidget {
  const DesignPage({super.key, required this.projectId});

  final String projectId;

  @override
  ConsumerState<DesignPage> createState() => _DesignPageState();
}

class _DesignPageState extends ConsumerState<DesignPage> {
  // Kept here, above the project reload, so a save does not clear results.
  bool _busy = false;
  String? _error;
  DesignResults? _results;
  int? _member;

  Future<void> _save(
    ProjectEnvelope env,
    ProjectDocument doc,
    String msg,
  ) async {
    final t = AppLocalizations.of(context);
    setState(() => _busy = true);
    try {
      await ref
          .read(projectRepositoryProvider)
          .save(doc, expectedVersion: env.version);
      ref.invalidate(projectProvider(doc.id));
      if (mounted) showMessage(context, msg);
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

  Future<void> _run(ProjectDocument doc) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await ref
          .read(apiClientProvider)
          .runDesign(
            doc.model.json,
            method: doc.method,
            limits: {..._defaultLimits, ...doc.serviceability},
          );
      if (mounted) setState(() => _results = r);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final project = ref.watch(projectProvider(widget.projectId));
    return Scaffold(
      appBar: AppBar(title: Text(t.design)),
      body: project.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text(t.errorPrefix(e.toString()))),
        data: (loaded) => _body(context, t, loaded.value, loaded.fromCache),
      ),
    );
  }

  Widget _body(
    BuildContext context,
    AppLocalizations t,
    ProjectEnvelope env,
    bool readOnly,
  ) {
    final doc = env.document;
    final model = doc.model;
    final units = doc.units;
    final combos = model.combinations
        .where((c) => c.json['method'] == doc.method)
        .length;
    final r = _results;
    final theme = Theme.of(context);
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 960),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(t.designIntro),
            const SizedBox(height: 8),
            if (combos == 0)
              Card(
                child: ListTile(
                  key: const Key('design-needs-combos'),
                  leading: const Icon(Icons.info_outline),
                  title: Text(t.designNeedsCombos(doc.method)),
                ),
              ),
            Text(t.designLengths, style: theme.textTheme.titleMedium),
            Text(t.designLengthsHelp, style: theme.textTheme.bodySmall),
            for (final role in model.roleCounts.keys)
              _roleTile(context, t, env, role, readOnly),
            const SizedBox(height: 8),
            ListTile(
              key: const Key('design-limits'),
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.straighten),
              title: Text(t.serviceabilityLimits),
              subtitle: Text(_limitsText(doc)),
              trailing: const Icon(Icons.edit_outlined),
              onTap: readOnly || _busy ? null : () => _editLimits(env),
            ),
            const SizedBox(height: 8),
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: FilledButton.icon(
                key: const Key('btn-run-design'),
                onPressed: _busy || combos == 0 ? null : () => _run(doc),
                icon: const Icon(Icons.fact_check_outlined),
                label: Text(t.runDesign),
              ),
            ),
            if (_busy) ...[
              const SizedBox(height: 12),
              const LinearProgressIndicator(),
              const SizedBox(height: 4),
              Text(t.designRunning),
            ],
            if (_error != null)
              Card(
                key: const Key('design-error'),
                child: ListTile(
                  leading: const Icon(Icons.error, color: StatusColors.fail),
                  title: Text(_error!),
                ),
              ),
            if (r != null) ..._resultWidgets(context, t, doc, units, r),
          ],
        ),
      ),
    );
  }

  String _limitsText(ProjectDocument doc) {
    final l = {..._defaultLimits, ...doc.serviceability};
    return 'L/${formatNumber((l['vertical_ratio'] as num).toDouble())} · '
        'H/${formatNumber((l['drift_ratio'] as num).toDouble())} · '
        'W × ${formatNumber((l['wind_factor'] as num).toDouble())}';
  }

  Widget _roleTile(
    BuildContext context,
    AppLocalizations t,
    ProjectEnvelope env,
    String role,
    bool readOnly,
  ) {
    final doc = env.document;
    final lengths = roleDesignLengths(doc.model.json, role);
    final unit = lengthUnit(doc.units);
    String show(String k) => lengths[k] == null
        ? t.memberLength
        : '${formatNumber(toDisplayLength(lengths[k]!, doc.units))} $unit';
    return Card(
      child: ListTile(
        key: Key('design-role-$role'),
        leading: Container(width: 14, height: 4, color: roleColors[role]),
        title: Text(roleLabel(t, role)),
        subtitle: Text(
          'Lcx: ${show('lc_major')} · Lcy: ${show('lc_minor')} · '
          'Lb+z: ${show('lb_pos')} · Lb−z: ${show('lb_neg')}',
        ),
        trailing: const Icon(Icons.edit_outlined),
        onTap: readOnly || _busy ? null : () => _editRole(env, role),
      ),
    );
  }

  Future<void> _editRole(ProjectEnvelope env, String role) async {
    final t = AppLocalizations.of(context);
    final doc = env.document;
    final unit = lengthUnit(doc.units);
    final current = roleDesignLengths(doc.model.json, role);
    final labels = {
      'lc_major': t.lcMajor(unit),
      'lc_minor': t.lcMinor(unit),
      'lb_pos': t.lbPos(unit),
      'lb_neg': t.lbNeg(unit),
    };
    final values = await _numberDialog(
      roleLabel(t, role),
      {
        for (final k in designLengthKeys)
          k: current[k] == null
              ? null
              : toDisplayLength(current[k]!, doc.units),
      },
      labels,
      t.designLengthsHelp,
    );
    if (values == null || !mounted) return;
    final model = setRoleDesignLengths(doc.model.json, role, {
      for (final e in values.entries)
        e.key: e.value == null ? null : fromDisplayLength(e.value!, doc.units),
    });
    setState(() => _results = null);
    await _save(env, doc.withModel(model), t.designLengthsSaved);
  }

  Future<void> _editLimits(ProjectEnvelope env) async {
    final t = AppLocalizations.of(context);
    final doc = env.document;
    final l = {..._defaultLimits, ...doc.serviceability};
    final values = await _numberDialog(
      t.serviceabilityLimits,
      {for (final k in _defaultLimits.keys) k: (l[k] as num).toDouble()},
      {
        'vertical_ratio': t.verticalRatio,
        'drift_ratio': t.driftRatio,
        'wind_factor': t.windFactor,
      },
      t.serviceabilityHelp,
      required: true,
    );
    if (values == null || !mounted) return;
    await _save(
      env,
      doc.withServiceability({...doc.serviceability, ...values}),
      t.projectSaved,
    );
  }

  /// Dialog of number fields; empty = null unless [required].
  Future<Map<String, double?>?> _numberDialog(
    String title,
    Map<String, double?> initial,
    Map<String, String> labels,
    String help, {
    bool required = false,
  }) {
    final t = AppLocalizations.of(context);
    final ctrls = {
      for (final e in initial.entries)
        e.key: TextEditingController(
          text: e.value == null ? '' : formatNumber(e.value!),
        ),
    };
    final formKey = GlobalKey<FormState>();
    return showDialog<Map<String, double?>>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: Form(
          key: formKey,
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(help, style: Theme.of(context).textTheme.bodySmall),
                for (final e in ctrls.entries)
                  TextFormField(
                    key: Key('design-field-${e.key}'),
                    controller: e.value,
                    keyboardType: const TextInputType.numberWithOptions(
                      decimal: true,
                    ),
                    decoration: InputDecoration(
                      labelText: labels[e.key],
                      hintText: required ? null : t.memberLength,
                    ),
                    validator: (s) {
                      final v = (s ?? '').trim();
                      if (v.isEmpty) return required ? t.requiredField : null;
                      final n = double.tryParse(v);
                      return n == null || n <= 0 ? t.mustBePositive : null;
                    },
                  ),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t.cancel),
          ),
          FilledButton(
            key: const Key('design-dialog-ok'),
            onPressed: () {
              if (!formKey.currentState!.validate()) return;
              Navigator.pop(context, {
                for (final e in ctrls.entries)
                  e.key: e.value.text.trim().isEmpty
                      ? null
                      : double.parse(e.value.text.trim()),
              });
            },
            child: Text(t.save),
          ),
        ],
      ),
    );
  }

  // ------------------------------------------------------------- results

  static Color statusColor(MemberDesign m) => switch (m.status) {
    'FAIL' || 'ERROR' => StatusColors.fail,
    'NOT_IMPLEMENTED' => StatusColors.notImplemented,
    _ => (m.ratio ?? 0) > 0.9 ? StatusColors.warning : StatusColors.pass,
  };

  String _statusLabel(AppLocalizations t, String s) => switch (s) {
    'PASS' => t.statusPass,
    'FAIL' => t.statusFail,
    'NOT_IMPLEMENTED' => t.statusNotChecked,
    _ => t.statusError,
  };

  String _checkLabel(AppLocalizations t, String name) => switch (name) {
    'tension' => t.checkTension,
    'compression' => t.checkCompression,
    'flexure_major' => t.checkFlexureMajor,
    'flexure_minor' => t.checkFlexureMinor,
    'shear_major' => t.checkShearMajor,
    'shear_minor' => t.checkShearMinor,
    _ => t.checkCombined,
  };

  String _value(DesignCheck c, double v, String units) {
    if (c.isCombined) return formatNumber(v);
    return c.isMoment
        ? '${formatNumber(toDisplayMoment(v, units))} ${momentUnit(units)}'
        : '${formatNumber(toDisplayForce(v, units))} ${forceUnit(units)}';
  }

  List<Widget> _resultWidgets(
    BuildContext context,
    AppLocalizations t,
    ProjectDocument doc,
    String units,
    DesignResults r,
  ) {
    final theme = Theme.of(context);
    final sorted = [...r.members]
      ..sort((a, b) => (b.ratio ?? -1).compareTo(a.ratio ?? -1));
    final colors = {for (final m in r.members) m.member: statusColor(m)};
    final other = r.members.length - r.count('PASS') - r.count('FAIL');
    final selected = r.members.where((m) => m.member == _member).firstOrNull;
    return [
      const SizedBox(height: 12),
      Card(
        key: const Key('design-label'),
        child: ListTile(
          leading: Icon(
            r.validated ? Icons.verified : Icons.report,
            color: r.validated ? StatusColors.pass : StatusColors.warning,
          ),
          title: Text(r.label),
          subtitle: Text(
            [
              t.designRuns(r.variants),
              if (!r.validated) t.notValidated,
            ].join(' · '),
          ),
        ),
      ),
      for (final w in r.warnings)
        ListTile(
          dense: true,
          leading: const Icon(Icons.warning_amber, color: StatusColors.warning),
          title: Text(w),
        ),
      Text(
        t.designSummary(r.count('PASS'), r.count('FAIL'), other),
        key: const Key('design-summary'),
        style: theme.textTheme.titleMedium,
      ),
      const SizedBox(height: 8),
      ModelView(
        model: doc.model,
        height: 360,
        memberColors: colors,
        selected: _member,
        onSelect: (m) => setState(() => _member = m?.id),
      ),
      Text(t.designLegend, style: theme.textTheme.bodySmall),
      if (selected != null) _memberCard(context, t, units, selected),
      const SizedBox(height: 8),
      for (final m in sorted)
        Card(
          key: Key('design-member-${m.member}'),
          child: ListTile(
            selected: m.member == _member,
            leading: Icon(Icons.circle, color: statusColor(m), size: 16),
            title: Text(
              '${t.member} ${m.member} · ${roleLabel(t, m.role)} · ${m.section}',
            ),
            subtitle: Text(
              [
                _statusLabel(t, m.status),
                if (m.ratio != null) m.ratio!.toStringAsFixed(3),
                if (m.governing != null) _checkLabel(t, m.governing!),
              ].join(' · '),
            ),
            onTap: () => setState(() => _member = m.member),
          ),
        ),
      if (r.serviceability.isNotEmpty) ...[
        const SizedBox(height: 8),
        Text(t.serviceability, style: theme.textTheme.titleMedium),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: DataTable(
            key: const Key('serviceability-table'),
            columnSpacing: 16,
            columns: [
              DataColumn(label: Text(t.member)),
              const DataColumn(label: Text('')),
              DataColumn(label: Text(t.loads)),
              DataColumn(numeric: true, label: Text('δ (${dimUnit(units)})')),
              DataColumn(numeric: true, label: Text('lim (${dimUnit(units)})')),
              const DataColumn(numeric: true, label: Text('δ/lim')),
            ],
            rows: [
              for (final c in r.serviceability)
                DataRow(
                  cells: [
                    DataCell(Text('${c.member}')),
                    DataCell(
                      Text(
                        c.kind == 'drift'
                            ? t.deflectionDrift
                            : t.deflectionVertical,
                      ),
                    ),
                    DataCell(Text(c.loadCase)),
                    DataCell(Text(formatNumber(toDisplayDim(c.value, units)))),
                    DataCell(Text(formatNumber(toDisplayDim(c.limit, units)))),
                    DataCell(
                      Text(
                        c.ratio.toStringAsFixed(2),
                        style: TextStyle(
                          color: c.status == 'PASS'
                              ? StatusColors.pass
                              : StatusColors.fail,
                        ),
                      ),
                    ),
                  ],
                ),
            ],
          ),
        ),
      ],
    ];
  }

  Widget _memberCard(
    BuildContext context,
    AppLocalizations t,
    String units,
    MemberDesign m,
  ) {
    final theme = Theme.of(context);
    String len(double mm) =>
        '${formatNumber(toDisplayLength(mm, units))} ${lengthUnit(units)}';
    return Card(
      key: const Key('design-member-card'),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.circle, color: statusColor(m), size: 16),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    '${t.member} ${m.member} · ${m.section} · ${m.material} · '
                    '${_statusLabel(t, m.status)}',
                    style: theme.textTheme.titleSmall,
                  ),
                ),
              ],
            ),
            Text(
              [for (final e in m.lengths.entries) '${e.key} = ${len(e.value)}']
                  .join(' · '),
              style: theme.textTheme.bodySmall,
            ),
            for (final n in m.notes)
              Text(
                n,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: StatusColors.warning,
                ),
              ),
            for (final c in m.checks)
              ExpansionTile(
                key: Key('check-${m.member}-${c.name}'),
                tilePadding: EdgeInsets.zero,
                title: Text(
                  '${_checkLabel(t, c.name)}: ${c.ratio.toStringAsFixed(3)}',
                  style: TextStyle(
                    color: c.ratio > 1 ? StatusColors.fail : null,
                    fontWeight: c.name == m.governing ? FontWeight.bold : null,
                  ),
                ),
                subtitle: Text(
                  '${c.clause} · ${c.limitState}\n'
                  '${t.checkAt(c.combination, len(c.x))}',
                ),
                children: [
                  Align(
                    alignment: AlignmentDirectional.centerStart,
                    child: Text(
                      c.isCombined
                          ? [
                              for (final e in c.details.entries)
                                '${e.key} = ${e.key.startsWith('M') ? _value(_moment, e.value, units) : _value(_force, e.value, units)}',
                            ].join('\n')
                          : [
                              '${_value(c, c.demand, units)} / ${_value(c, c.capacity, units)}',
                              for (final e in c.details.entries)
                                '${e.key} = ${formatNumber(e.value)}',
                              ...c.notes,
                            ].join('\n'),
                      style: theme.textTheme.bodySmall,
                    ),
                  ),
                ],
              ),
          ],
        ),
      ),
    );
  }

  static final _moment = DesignCheck.fromJson(const {
    'name': 'flexure_major',
    'clause': '',
    'limit_state': '',
    'ratio': 0,
    'demand': 0,
    'capacity': 0,
    'combination': '',
    'x': 0,
  });
  static final _force = DesignCheck.fromJson(const {
    'name': 'compression',
    'clause': '',
    'limit_state': '',
    'ratio': 0,
    'demand': 0,
    'capacity': 0,
    'combination': '',
    'x': 0,
  });
}
