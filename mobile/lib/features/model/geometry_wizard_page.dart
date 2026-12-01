import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../core/api_client.dart';
import '../../core/units.dart';
import '../../core/widgets/feedback.dart';
import '../../data/models.dart';
import '../../data/structural.dart';
import '../../l10n/app_localizations.dart';
import 'model_edits.dart';
import 'model_labels.dart';
import 'model_view.dart';
import 'issue_list.dart';

enum _Kind { length, integer, choice, toggle, lengthList, intList, percent }

class _Field {
  const _Field(
    this.key,
    this.kind,
    this.initial, {
    this.choices = const [],
    this.when,
  });

  final String key;
  final _Kind kind;

  /// Initial value in SI display units (metres) or as typed.
  final Object initial;
  final List<String> choices;
  final bool Function(Map<String, Object?> values)? when;
}

bool _notSingle(Map<String, Object?> v) => v['single_frame'] != true;

final _fields = <String, List<_Field>>{
  'frame-building': [
    _Field(
      'roof',
      _Kind.choice,
      'gable',
      choices: ['gable', 'mono_slope', 'flat'],
    ),
    _Field('width', _Kind.length, 24.0),
    _Field('spans', _Kind.lengthList, ''),
    _Field('eave_height', _Kind.length, 7.0),
    _Field('ridge_height', _Kind.length, 8.2, when: (v) => v['roof'] != 'flat'),
    _Field('base', _Kind.choice, 'pinned', choices: ['pinned', 'fixed']),
    _Field('single_frame', _Kind.toggle, false),
    _Field('length', _Kind.length, 48.0, when: _notSingle),
    _Field('bays', _Kind.integer, 8, when: _notSingle),
    _Field('bracing_bays', _Kind.intList, '1, 8', when: _notSingle),
  ],
  'canopy': [
    _Field('column_height', _Kind.length, 3.5),
    _Field('cantilever_left', _Kind.length, 2.5),
    _Field('cantilever_right', _Kind.length, 2.5),
    _Field('slope', _Kind.percent, 5.0),
    _Field('base', _Kind.choice, 'fixed', choices: ['pinned', 'fixed']),
    _Field('single_frame', _Kind.toggle, false),
    _Field('length', _Kind.length, 25.0, when: _notSingle),
    _Field('bays', _Kind.integer, 5, when: _notSingle),
  ],
  'truss': [
    _Field(
      'pattern',
      _Kind.choice,
      'pratt',
      choices: ['pratt', 'howe', 'warren'],
    ),
    _Field('span', _Kind.length, 24.0),
    _Field('depth', _Kind.length, 2.0),
    _Field('panels', _Kind.integer, 12),
  ],
};

/// Builds the engine parameters (mm) from the form values (display units).
/// Throws [FormatException] with the field key when a list cannot be read.
Map<String, dynamic> buildTemplateParams(
  String template,
  Map<String, Object?> values,
  String units,
) {
  final out = <String, dynamic>{};
  for (final f in _fields[template]!) {
    if (f.when != null && !f.when!(values)) continue;
    final v = values[f.key];
    switch (f.kind) {
      case _Kind.length:
        out[f.key] = fromDisplayLength(v as double, units);
      case _Kind.percent:
        out[f.key] = (v as double) / 100;
      case _Kind.integer || _Kind.choice || _Kind.toggle:
        out[f.key] = v;
      case _Kind.lengthList:
        final items = _splitList(v as String? ?? '', f.key);
        if (items.isNotEmpty) {
          out[f.key] = [
            for (final x in items) fromDisplayLength(double.parse(x), units),
          ];
        }
      case _Kind.intList:
        out[f.key] = [
          for (final x in _splitList(v as String? ?? '', f.key)) int.parse(x),
        ];
    }
  }
  return out;
}

List<String> _splitList(String raw, String key) {
  final items = raw
      .split(RegExp(r'[,;\s]+'))
      .where((s) => s.isNotEmpty)
      .toList();
  for (final s in items) {
    if (double.tryParse(s) == null) throw FormatException(key);
  }
  return items;
}

class GeometryWizardPage extends ConsumerStatefulWidget {
  const GeometryWizardPage({super.key, required this.projectId});

  final String projectId;

  @override
  ConsumerState<GeometryWizardPage> createState() => _GeometryWizardPageState();
}

class _GeometryWizardPageState extends ConsumerState<GeometryWizardPage> {
  final _formKey = GlobalKey<FormState>();
  String _template = 'frame-building';
  final Map<String, Map<String, Object?>> _values = {};
  String? _unitsInitialised;
  TemplateResult? _preview;
  Map<String, dynamic>? _previewParams;
  bool _busy = false;

  Map<String, Object?> get _current => _values[_template]!;

  void _initValues(String units) {
    if (_unitsInitialised == units) return;
    _unitsInitialised = units;
    for (final e in _fields.entries) {
      _values[e.key] = {
        for (final f in e.value)
          f.key: f.kind == _Kind.length
              ? double.parse(
                  formatNumber(
                    toDisplayLength(
                      fromDisplayLength(f.initial as double, 'SI'),
                      units,
                    ),
                  ),
                )
              : f.initial,
      };
    }
  }

  String _label(AppLocalizations t, String key, String units) {
    final u = lengthUnit(units);
    return switch (key) {
      'roof' => t.fieldRoof,
      'width' => '${t.fieldWidth} ($u)',
      'spans' => '${t.fieldSpans} ($u)',
      'eave_height' => '${t.fieldEaveHeight} ($u)',
      'ridge_height' => '${t.fieldRidgeHeight} ($u)',
      'base' => t.fieldBase,
      'single_frame' => t.fieldSingleFrame,
      'length' => '${t.fieldLength} ($u)',
      'bays' => t.fieldBays,
      'bracing_bays' => t.fieldBracingBays,
      'column_height' => '${t.fieldColumnHeight} ($u)',
      'cantilever_left' => '${t.fieldCantileverLeft} ($u)',
      'cantilever_right' => '${t.fieldCantileverRight} ($u)',
      'slope' => '${t.fieldSlope} (%)',
      'pattern' => t.fieldPattern,
      'span' => '${t.fieldSpan} ($u)',
      'depth' => '${t.fieldDepth} ($u)',
      'panels' => t.fieldPanels,
      _ => key,
    };
  }

  String _choiceLabel(AppLocalizations t, String v) => switch (v) {
    'gable' => t.roofGable,
    'mono_slope' => t.roofMonoSlope,
    'flat' => t.roofFlat,
    'pinned' => t.basePinned,
    'fixed' => t.baseFixed,
    'pratt' => 'Pratt',
    'howe' => 'Howe',
    'warren' => 'Warren',
    _ => v,
  };

  String? _help(AppLocalizations t, String key) => switch (key) {
    'spans' => t.helpSpans,
    'bracing_bays' => t.helpBracingBays,
    'ridge_height' => t.helpRidgeHeight,
    'slope' => t.helpSlope,
    _ => null,
  };

  Future<void> _generate(String units) async {
    final t = AppLocalizations.of(context);
    if (!_formKey.currentState!.validate()) return;
    _formKey.currentState!.save();
    final Map<String, dynamic> params;
    try {
      params = buildTemplateParams(_template, _current, units);
    } on FormatException catch (e) {
      showMessage(
        context,
        t.invalidList(_label(t, e.message, units)),
        error: true,
      );
      return;
    }
    setState(() => _busy = true);
    try {
      final r = await ref
          .read(apiClientProvider)
          .generateTemplate(_template, params);
      if (mounted) {
        setState(() {
          _preview = r;
          _previewParams = params;
        });
      }
    } on ApiException catch (e) {
      if (mounted) showMessage(context, t.errorPrefix(e.message), error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _save(ProjectEnvelope env) async {
    final t = AppLocalizations.of(context);
    final preview = _preview!;
    final existing = env.document.model;
    if (!existing.isEmpty) {
      final ok = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(t.replaceGeometryTitle),
          content: Text(t.replaceGeometryBody(existing.members.length)),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: Text(t.cancel),
            ),
            FilledButton(
              key: const Key('btn-confirm-replace'),
              onPressed: () => Navigator.pop(context, true),
              child: Text(t.replace),
            ),
          ],
        ),
      );
      if (ok != true) return;
    }
    final doc = env.document.withModel(
      applyTemplate(existing.json, _template, _previewParams!, preview),
    );
    setState(() => _busy = true);
    try {
      await ref
          .read(projectRepositoryProvider)
          .save(doc, expectedVersion: env.version);
      ref.invalidate(projectProvider(widget.projectId));
      ref.invalidate(projectListProvider);
      if (mounted) {
        showMessage(context, t.geometrySaved);
        context.go('/projects/${widget.projectId}/model');
      }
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

  Widget _fieldWidget(AppLocalizations t, _Field f, String units) {
    final label = _label(t, f.key, units);
    final value = _current[f.key];
    final key = Key('field-${f.key}');
    switch (f.kind) {
      case _Kind.choice:
        return DropdownButtonFormField<String>(
          key: key,
          initialValue: value as String,
          decoration: InputDecoration(labelText: label),
          items: [
            for (final c in f.choices)
              DropdownMenuItem(value: c, child: Text(_choiceLabel(t, c))),
          ],
          onChanged: (v) => setState(() {
            _current[f.key] = v;
            _preview = null;
          }),
        );
      case _Kind.toggle:
        return SwitchListTile(
          key: key,
          contentPadding: EdgeInsets.zero,
          title: Text(label),
          value: value as bool,
          onChanged: (v) => setState(() {
            _current[f.key] = v;
            _preview = null;
          }),
        );
      case _Kind.length || _Kind.percent || _Kind.integer:
        final isInt = f.kind == _Kind.integer;
        return TextFormField(
          key: ValueKey('$_template-${f.key}-$units'),
          initialValue: isInt ? '$value' : formatNumber(value as double),
          decoration: InputDecoration(
            labelText: label,
            helperText: _help(t, f.key),
          ),
          keyboardType: const TextInputType.numberWithOptions(
            decimal: true,
            signed: true,
          ),
          validator: (s) {
            final parsed = isInt
                ? int.tryParse(s?.trim() ?? '')
                : double.tryParse(s?.trim() ?? '');
            return parsed == null ? t.invalidNumber : null;
          },
          onChanged: (_) =>
              _preview == null ? null : setState(() => _preview = null),
          onSaved: (s) => _current[f.key] = isInt
              ? int.parse(s!.trim())
              : double.parse(s!.trim()),
        );
      case _Kind.lengthList || _Kind.intList:
        return TextFormField(
          key: ValueKey('$_template-${f.key}-$units'),
          initialValue: value as String,
          decoration: InputDecoration(
            labelText: label,
            helperText: _help(t, f.key),
          ),
          onChanged: (_) =>
              _preview == null ? null : setState(() => _preview = null),
          onSaved: (s) => _current[f.key] = s ?? '',
        );
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final project = ref.watch(projectProvider(widget.projectId));
    return Scaffold(
      appBar: AppBar(title: Text(t.geometryWizard)),
      body: project.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text(t.errorPrefix(e.toString()))),
        data: (loaded) {
          final env = loaded.value;
          final units = env.document.units;
          _initValues(units);
          if (loaded.fromCache) {
            return Center(child: Text(t.offlineCached));
          }
          final preview = _preview;
          return Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 820),
              child: Form(
                key: _formKey,
                child: ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    SegmentedButton<String>(
                      key: const Key('template-choice'),
                      segments: [
                        for (final n in templateNames)
                          ButtonSegment(
                            value: n,
                            label: Text(templateLabel(t, n)),
                          ),
                      ],
                      selected: {_template},
                      onSelectionChanged: (s) => setState(() {
                        _template = s.first;
                        _preview = null;
                      }),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      t.templateNote,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 16),
                    for (final f in _fields[_template]!)
                      if (f.when == null || f.when!(_current))
                        Padding(
                          padding: const EdgeInsets.only(bottom: 12),
                          child: _fieldWidget(t, f, units),
                        ),
                    FilledButton.tonalIcon(
                      key: const Key('btn-generate'),
                      onPressed: _busy ? null : () => _generate(units),
                      icon: const Icon(Icons.auto_awesome_motion),
                      label: Text(t.generatePreview),
                    ),
                    if (preview != null) ...[
                      const SizedBox(height: 16),
                      Text(
                        t.preview,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 8),
                      Builder(
                        builder: (context) {
                          final m = StructuralModel(preview.model);
                          return Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              ModelView(model: m, height: 300),
                              RoleLegend(model: m),
                              const SizedBox(height: 8),
                              Text(
                                t.modelCounts(
                                  m.nodes.length,
                                  m.members.length,
                                  m.supports.length,
                                ),
                              ),
                              _SummaryTable(
                                summary: preview.summary,
                                units: units,
                              ),
                              const SizedBox(height: 8),
                              IssueList(issues: preview.issues),
                            ],
                          );
                        },
                      ),
                      const SizedBox(height: 12),
                      FilledButton.icon(
                        key: const Key('btn-save-geometry'),
                        onPressed: _busy ? null : () => _save(env),
                        icon: const Icon(Icons.save),
                        label: Text(t.saveToProject),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}

class _SummaryTable extends StatelessWidget {
  const _SummaryTable({required this.summary, required this.units});

  final Map<String, dynamic> summary;
  final String units;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    String fmt(String k, Object? v) {
      if (v is! num) return '$v';
      if (k.endsWith('_mm')) {
        return '${formatNumber(toDisplayLength(v.toDouble(), units))} ${lengthUnit(units)}';
      }
      if (k.endsWith('_deg')) return '${formatNumber(v.toDouble())}°';
      return '$v';
    }

    String label(String k) => switch (k) {
      'frames' => t.sumFrames,
      'frame_spacing_mm' => t.sumFrameSpacing,
      'spans' => t.sumSpans,
      'eave_height_mm' => t.fieldEaveHeight,
      'ridge_height_mm' => t.fieldRidgeHeight,
      'roof_slope_deg' => t.sumRoofSlope,
      'roof_slope_left_deg' => t.sumRoofSlopeLeft,
      'roof_slope_right_deg' => t.sumRoofSlopeRight,
      'panels' => t.fieldPanels,
      'panel_length_mm' => t.sumPanelLength,
      'depth_mm' => t.fieldDepth,
      _ => k,
    };

    return Wrap(
      spacing: 16,
      children: [
        for (final e in summary.entries)
          Text(
            '${label(e.key)}: ${fmt(e.key, e.value)}',
            style: Theme.of(context).textTheme.bodySmall,
          ),
      ],
    );
  }
}
