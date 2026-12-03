import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/units.dart';
import '../../core/widgets/feedback.dart';
import '../../data/connections.dart';
import '../../data/models.dart';
import '../../l10n/app_localizations.dart';
import 'connection_specs.dart';

/// Connection design to AISC 360-22 Chapter J: shear tab, brace gusset and
/// pinned base plate. Inputs are saved in settings.connections.
class ConnectionsPage extends ConsumerStatefulWidget {
  const ConnectionsPage({super.key, required this.projectId});

  final String projectId;

  @override
  ConsumerState<ConnectionsPage> createState() => _ConnectionsPageState();
}

class _ConnectionsPageState extends ConsumerState<ConnectionsPage> {
  final _formKey = GlobalKey<FormState>();
  final _ctrl = <String, TextEditingController>{};
  final _values = <String, Object>{};
  String _type = 'shear_tab';
  String? _loadedFor;
  bool _busy = false;
  String? _error;
  ConnectionResult? _result;

  ConnectionType get _spec => connectionTypes.firstWhere((c) => c.key == _type);

  @override
  void dispose() {
    for (final c in _ctrl.values) {
      c.dispose();
    }
    super.dispose();
  }

  double _toDisplay(Conv c, double v, String u) => switch (c) {
    Conv.force => toDisplayForce(v, u),
    Conv.dim => toDisplayDim(v, u),
    Conv.stress => toDisplayStress(v, u),
    Conv.moment => toDisplayMoment(v, u),
    Conv.area => toDisplayArea(v, u),
    Conv.none => v,
  };

  double _fromDisplay(Conv c, double v, String u) => switch (c) {
    Conv.force => fromDisplayForce(v, u),
    Conv.dim => fromDisplayDim(v, u),
    Conv.stress => fromDisplayStress(v, u),
    Conv.moment => fromDisplayMoment(v, u),
    Conv.area => fromDisplayArea(v, u),
    Conv.none => v,
  };

  String _unit(Conv c, String u) => switch (c) {
    Conv.force => ' (${forceUnit(u)})',
    Conv.dim => ' (${dimUnit(u)})',
    Conv.stress => ' (${stressUnit(u)})',
    Conv.moment => ' (${momentUnit(u)})',
    Conv.area => ' (${areaUnit(u)})',
    Conv.none => '',
  };

  void _load(ProjectDocument doc) {
    final saved = doc.connections[_type] as Map<String, dynamic>?;
    final i = {...connectionDefaults(_type), ...?saved};
    _values.clear();
    for (final f in _spec.fields) {
      final v = i[f.key];
      switch (f.kind) {
        case Kind.number:
          (_ctrl[f.key] ??= TextEditingController()).text = formatNumber(
            _toDisplay(f.conv, (v as num).toDouble(), doc.units),
          );
        case Kind.integer:
          (_ctrl[f.key] ??= TextEditingController()).text = '$v';
        case Kind.toggle:
          _values[f.key] = v as bool;
        case Kind.choice:
          _values[f.key] = '$v';
      }
    }
    _result = null;
    _error = null;
    _loadedFor = '${doc.id}/$_type';
  }

  Map<String, dynamic>? _inputs(String units) {
    if (!_formKey.currentState!.validate()) return null;
    return {
      for (final f in _spec.fields)
        f.key: switch (f.kind) {
          Kind.number => _fromDisplay(
            f.conv,
            double.parse(_ctrl[f.key]!.text.trim()),
            units,
          ),
          Kind.integer => int.parse(_ctrl[f.key]!.text.trim()),
          _ => _values[f.key],
        },
    };
  }

  Future<void> _save(ProjectEnvelope env) async {
    final t = AppLocalizations.of(context);
    final inputs = _inputs(env.document.units);
    if (inputs == null) return;
    setState(() => _busy = true);
    try {
      await ref
          .read(projectRepositoryProvider)
          .save(
            env.document.withConnection(_type, inputs),
            expectedVersion: env.version,
          );
      ref.invalidate(projectProvider(env.document.id));
      if (mounted) showMessage(context, t.connectionSaved);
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
    final inputs = _inputs(doc.units);
    if (inputs == null) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await ref
          .read(apiClientProvider)
          .designConnection(_spec.path, connectionRequest(inputs, doc.method));
      if (mounted) setState(() => _result = r);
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
      appBar: AppBar(title: Text(t.connections)),
      body: project.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text(t.errorPrefix(e.toString()))),
        data: (loaded) {
          final env = loaded.value;
          if (_loadedFor != '${env.document.id}/$_type') _load(env.document);
          return _body(context, t, env, loaded.fromCache);
        },
      ),
    );
  }

  Widget _field(AppLocalizations t, FieldSpec f, String units) {
    final label = '${fieldLabel(t, f.key, _type)}${_unit(f.conv, units)}';
    void changed(Object v) => setState(() {
      _values[f.key] = v;
      _result = null;
    });
    switch (f.kind) {
      case Kind.toggle:
        return SwitchListTile(
          key: Key('conn-${f.key}'),
          contentPadding: EdgeInsets.zero,
          dense: true,
          title: Text(label),
          value: _values[f.key]! as bool,
          onChanged: (v) => changed(v),
        );
      case Kind.choice:
        return DropdownButtonFormField<String>(
          key: Key('conn-${f.key}'),
          isExpanded: true,
          initialValue: _values[f.key]! as String,
          decoration: InputDecoration(labelText: label),
          items: [
            for (final o in f.options)
              DropdownMenuItem(value: o, child: Text(o)),
          ],
          onChanged: (v) => changed(v!),
        );
      case Kind.number:
      case Kind.integer:
        return TextFormField(
          key: Key('conn-${f.key}'),
          controller: _ctrl[f.key],
          keyboardType: TextInputType.numberWithOptions(
            decimal: f.kind == Kind.number,
          ),
          decoration: InputDecoration(labelText: label),
          onChanged: (_) => setState(() => _result = null),
          validator: (s) {
            final text = (s ?? '').trim();
            if (f.kind == Kind.integer) {
              final n = int.tryParse(text);
              return n == null || n < 1 ? t.mustBePositive : null;
            }
            final v = double.tryParse(text);
            if (v == null) return t.requiredField;
            if (f.allowZero) return v < 0 ? t.mustBeNonNegative : null;
            return v <= 0 ? t.mustBePositive : null;
          },
        );
    }
  }

  Widget _group(AppLocalizations t, FieldGroup g, String units) {
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 12),
        Text(groupLabel(t, g.title), style: theme.textTheme.titleMedium),
        LayoutBuilder(
          builder: (context, box) {
            final cols = box.maxWidth >= 600 ? 3 : 2;
            final w = (box.maxWidth - 12 * (cols - 1)) / cols;
            return Wrap(
              spacing: 12,
              crossAxisAlignment: WrapCrossAlignment.end,
              children: [
                for (final f in g.fields)
                  SizedBox(
                    width:
                        f.kind == Kind.toggle ||
                            (cols == 2 &&
                                fieldLabel(t, f.key, _type).length +
                                        _unit(f.conv, units).length >
                                    22)
                        ? box.maxWidth
                        : w,
                    child: _field(t, f, units),
                  ),
              ],
            );
          },
        ),
      ],
    );
  }

  Widget _body(
    BuildContext context,
    AppLocalizations t,
    ProjectEnvelope env,
    bool readOnly,
  ) {
    final doc = env.document;
    final r = _result;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 960),
        child: Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text(t.connectionsIntro),
              const SizedBox(height: 12),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: SegmentedButton<String>(
                  key: const Key('conn-type'),
                  segments: [
                    for (final c in connectionTypes)
                      ButtonSegment(
                        value: c.key,
                        label: Text(
                          connectionLabel(t, c.key),
                          key: Key('conn-type-${c.key}'),
                        ),
                      ),
                  ],
                  selected: {_type},
                  onSelectionChanged: _busy
                      ? null
                      : (s) => setState(() {
                          _type = s.first;
                          _load(doc);
                        }),
                ),
              ),
              if (_type == 'base_plate' || _type == 'end_plate')
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    _type == 'base_plate' ? t.basePlateScope : t.endPlateScope,
                    key: const Key('conn-scope'),
                    style: Theme.of(context).textTheme.bodySmall
                        ?.copyWith(color: StatusColors.warning),
                  ),
                ),
              for (final g in _spec.groups) _group(t, g, doc.units),
              const SizedBox(height: 16),
              Wrap(
                spacing: 12,
                runSpacing: 8,
                children: [
                  FilledButton.icon(
                    key: const Key('btn-run-connection'),
                    onPressed: _busy ? null : () => _run(doc),
                    icon: const Icon(Icons.fact_check_outlined),
                    label: Text(t.checkConnection),
                  ),
                  OutlinedButton.icon(
                    key: const Key('btn-save-connection'),
                    onPressed: _busy || readOnly ? null : () => _save(env),
                    icon: const Icon(Icons.save_outlined),
                    label: Text(t.save),
                  ),
                ],
              ),
              if (_busy) ...[
                const SizedBox(height: 12),
                const LinearProgressIndicator(),
              ],
              if (_error != null)
                Card(
                  key: const Key('conn-error'),
                  child: ListTile(
                    leading: const Icon(Icons.error, color: StatusColors.fail),
                    title: Text(_error!),
                  ),
                ),
              if (r != null) ..._results(context, t, doc.units, r),
            ],
          ),
        ),
      ),
    );
  }

  // ------------------------------------------------------------- results

  String _value(ConnectionCheck c, double v, String units) {
    final us = isUs(units);
    return switch (resultUnit(_result?.connection ?? '', c.name)) {
      ResultUnit.moment =>
        '${formatNumber(toDisplayMoment(v, units))} ${momentUnit(units)}',
      // N·mm/mm = 1e-3 kN·m/m; kip·in/in for US
      ResultUnit.momentPerLength =>
        '${formatNumber(us ? toDisplayForce(v, units) : v / 1e3)} '
            '${us ? 'kip·in/in' : 'kN·m/m'}',
      // N/mm = kN/m; kip/in for US
      ResultUnit.forcePerLength =>
        '${formatNumber(us ? toDisplayForce(v, units) * mmPerInch : v)} '
            '${us ? 'kip/in' : 'kN/m'}',
      ResultUnit.length =>
        '${formatNumber(toDisplayDim(v, units))} ${dimUnit(units)}',
      ResultUnit.ratio => formatNumber(v),
      ResultUnit.force =>
        '${formatNumber(toDisplayForce(v, units))} ${forceUnit(units)}',
    };
  }

  List<Widget> _results(
    BuildContext context,
    AppLocalizations t,
    String units,
    ConnectionResult r,
  ) {
    final theme = Theme.of(context);
    final color = switch (r.status) {
      'FAIL' => StatusColors.fail,
      'INCOMPLETE' => StatusColors.warning,
      _ => (r.ratio ?? 0) > 0.9 ? StatusColors.warning : StatusColors.pass,
    };
    final status = switch (r.status) {
      'PASS' => t.statusPass,
      'FAIL' => t.statusFail,
      _ => t.statusIncomplete,
    };
    final govName = r.governing;
    final gov = r.checks.where((c) => c.name == govName).firstOrNull;
    return [
      const SizedBox(height: 12),
      Card(
        key: const Key('conn-result'),
        child: ListTile(
          leading: Icon(Icons.circle, color: color),
          title: Text(
            [
              status,
              if (r.ratio != null) r.ratio!.toStringAsFixed(3),
              if (gov != null) checkLabel(t, gov.name, gov.limitState),
            ].join(' · '),
            style: theme.textTheme.titleMedium,
          ),
          subtitle: Text(r.label),
        ),
      ),
      for (final n in r.notChecked)
        ListTile(
          key: const Key('conn-not-checked'),
          dense: true,
          leading: const Icon(Icons.block, color: StatusColors.notImplemented),
          title: Text('${t.notImplemented}: $n'),
        ),
      for (final w in r.warnings)
        ListTile(
          dense: true,
          leading: const Icon(Icons.warning_amber, color: StatusColors.warning),
          title: Text(w),
        ),
      for (final c in r.checks)
        ExpansionTile(
          key: Key('conn-check-${c.name}'),
          tilePadding: EdgeInsets.zero,
          title: Text(
            '${checkLabel(t, c.name, c.limitState)}: '
            '${c.ratio.toStringAsFixed(3)}',
            style: TextStyle(
              color: c.ratio > 1 ? StatusColors.fail : null,
              fontWeight: c.name == r.governing ? FontWeight.bold : null,
            ),
          ),
          subtitle: Text('${c.clause} · ${c.limitState}'),
          children: [
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: Text(
                [
                  '${_value(c, c.demand, units)} / '
                      '${_value(c, c.capacity, units)}',
                  for (final e in c.details.entries)
                    '${e.key} = ${formatNumber(e.value)}',
                ].join('\n'),
                style: theme.textTheme.bodySmall,
              ),
            ),
          ],
        ),
      const SizedBox(height: 8),
      Text(t.notesTitle, style: theme.textTheme.titleSmall),
      for (final n in r.notes) Text('• $n', style: theme.textTheme.bodySmall),
    ];
  }
}
