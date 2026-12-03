import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/units.dart';
import '../../core/widgets/feedback.dart';
import '../../data/coldformed.dart';
import '../../data/models.dart';
import '../../l10n/app_localizations.dart';

/// Inputs of one purlin or girt, in engine units (mm, kPa, degrees), as
/// saved in `settings.purlins[surface]` of the project file.
Map<String, dynamic> defaultPurlinInputs(String surface) => {
  'kind': surface == 'roof' ? 'cf_lipped_z' : 'cf_lipped_c',
  'D': 200.0,
  'B': 70.0,
  'lip': 20.0,
  't': 2.0,
  'R': 3.0,
  'material': 'A653-SS50-1',
  'span': 6000.0,
  'spacing': 1500.0,
  'slope_deg': 0.0,
  'dead_kpa': surface == 'roof' ? 0.10 : 0.0,
  'live_kpa': surface == 'roof' ? 0.57 : 0.0,
  'wind_in_kpa': 0.0,
  'wind_out_kpa': 0.0,
  'bridging': 1,
  'r_method': false,
  'insulation_mm': 0.0,
  'deflection_live': 180.0,
  'deflection_wind': 150.0,
  'wind_factor': 1.0,
};

/// Request body of POST /coldformed/purlin from saved [inputs].
Map<String, dynamic> purlinRequest(
  String surface,
  Map<String, dynamic> inputs,
  String method,
) => {
  'member': surface == 'roof' ? 'purlin' : 'girt',
  'section': {
    'kind': inputs['kind'],
    'id': 'P1',
    for (final k in ['D', 'B', 'lip', 't', 'R']) k: inputs[k],
  },
  'material': inputs['material'],
  'span': inputs['span'],
  'spacing': inputs['spacing'],
  'slope_deg': surface == 'roof' ? inputs['slope_deg'] : 0.0,
  'dead_kpa': inputs['dead_kpa'],
  'live_kpa': surface == 'roof' ? inputs['live_kpa'] : 0.0,
  'wind_in_kpa': inputs['wind_in_kpa'],
  'wind_out_kpa': inputs['wind_out_kpa'],
  'bridging': inputs['bridging'],
  'r_method': inputs['r_method'],
  'insulation_mm': inputs['r_method'] == true ? inputs['insulation_mm'] : 0.0,
  'method': method,
  'deflection_live': inputs['deflection_live'],
  'deflection_wind': inputs['deflection_wind'],
  'wind_factor': inputs['wind_factor'],
};

const _materials = {
  'A653-SS50-1': 'ASTM A653 SS Gr. 50 Cl. 1',
  'A1011-SS50': 'ASTM A1011 SS Gr. 50',
};

enum _Conv { dim, len, press, none }

/// Cold-formed purlin (roof) and girt (wall) design to AISI S100-16, with
/// a helper for the ASCE 7-22 Chapter 30 wind pressures.
class PurlinPage extends ConsumerStatefulWidget {
  const PurlinPage({super.key, required this.projectId});

  final String projectId;

  @override
  ConsumerState<PurlinPage> createState() => _PurlinPageState();
}

class _PurlinPageState extends ConsumerState<PurlinPage> {
  final _formKey = GlobalKey<FormState>();
  final _ctrl = <String, TextEditingController>{};
  String _surface = 'roof';
  String? _loadedFor;
  String _kind = 'cf_lipped_z';
  String _material = 'A653-SS50-1';
  int _bridging = 1;
  bool _rMethod = false;
  Map<String, dynamic>? _wind;
  bool _busy = false;
  String? _error;
  PurlinResult? _result;

  static const _fields = {
    'D': _Conv.dim,
    'B': _Conv.dim,
    'lip': _Conv.dim,
    't': _Conv.dim,
    'R': _Conv.dim,
    'span': _Conv.len,
    'spacing': _Conv.len,
    'slope_deg': _Conv.none,
    'dead_kpa': _Conv.press,
    'live_kpa': _Conv.press,
    'wind_in_kpa': _Conv.press,
    'wind_out_kpa': _Conv.press,
    'insulation_mm': _Conv.dim,
    'deflection_live': _Conv.none,
    'deflection_wind': _Conv.none,
    'wind_factor': _Conv.none,
  };

  @override
  void dispose() {
    for (final c in _ctrl.values) {
      c.dispose();
    }
    super.dispose();
  }

  double _toDisplay(_Conv c, double v, String units) => switch (c) {
    _Conv.dim => toDisplayDim(v, units),
    _Conv.len => toDisplayLength(v, units),
    _Conv.press => toDisplayPressure(v, units),
    _Conv.none => v,
  };

  double _fromDisplay(_Conv c, double v, String units) => switch (c) {
    _Conv.dim => fromDisplayDim(v, units),
    _Conv.len => fromDisplayLength(v, units),
    _Conv.press => fromDisplayPressure(v, units),
    _Conv.none => v,
  };

  /// Fills the form from the saved inputs of [_surface].
  void _load(ProjectDocument doc) {
    final saved = doc.purlins[_surface] as Map<String, dynamic>?;
    final i = {...defaultPurlinInputs(_surface), ...?saved};
    for (final e in _fields.entries) {
      final v = (i[e.key] as num).toDouble();
      (_ctrl[e.key] ??= TextEditingController()).text = formatNumber(
        _toDisplay(e.value, v, doc.units),
      );
    }
    _kind = i['kind'] as String;
    _material = i['material'] as String;
    _bridging = (i['bridging'] as num).toInt();
    _rMethod = i['r_method'] as bool;
    _wind = i['wind'] as Map<String, dynamic>?;
    _result = null;
    _error = null;
    _loadedFor = '${doc.id}/$_surface';
  }

  /// The form in engine units, or null when a field is invalid.
  Map<String, dynamic>? _inputs(String units) {
    if (!_formKey.currentState!.validate()) return null;
    return {
      for (final e in _fields.entries)
        e.key: _fromDisplay(
          e.value,
          double.parse(_ctrl[e.key]!.text.trim()),
          units,
        ),
      'kind': _kind,
      'material': _material,
      'bridging': _bridging,
      'r_method': _rMethod,
      'wind': ?_wind,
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
            env.document.withPurlins(_surface, inputs),
            expectedVersion: env.version,
          );
      ref.invalidate(projectProvider(env.document.id));
      if (mounted) showMessage(context, t.purlinSaved);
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
          .designPurlin(purlinRequest(_surface, inputs, doc.method));
      if (mounted) setState(() => _result = r);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _windHelper(ProjectDocument doc) async {
    final units = doc.units;
    double? read(String k, _Conv c) {
      final v = double.tryParse(_ctrl[k]!.text.trim());
      return v == null ? null : _fromDisplay(c, v, units);
    }

    final span = read('span', _Conv.len);
    final spacing = read('spacing', _Conv.len);
    if (span == null || spacing == null || span <= 0 || spacing <= 0) {
      _formKey.currentState!.validate();
      return;
    }
    final picked = await showDialog<(CCZone, Map<String, dynamic>)>(
      context: context,
      builder: (_) => _WindDialog(
        surface: _surface,
        units: units,
        span: span,
        spacing: spacing,
        slope: _surface == 'roof' ? read('slope_deg', _Conv.none) : null,
        initial: _wind,
      ),
    );
    if (picked == null || !mounted) return;
    final (zone, wind) = picked;
    setState(() {
      _wind = {...wind, 'zone': zone.zone};
      _ctrl['wind_in_kpa']!.text = formatNumber(
        toDisplayPressure(zone.pIn, units),
      );
      _ctrl['wind_out_kpa']!.text = formatNumber(
        toDisplayPressure(zone.pOut, units),
      );
      _result = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final project = ref.watch(projectProvider(widget.projectId));
    return Scaffold(
      appBar: AppBar(title: Text(t.purlins)),
      body: project.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text(t.errorPrefix(e.toString()))),
        data: (loaded) {
          final env = loaded.value;
          if (_loadedFor != '${env.document.id}/$_surface') _load(env.document);
          return _body(context, t, env, loaded.fromCache);
        },
      ),
    );
  }

  Widget _field(
    String key,
    String label,
    String units, {
    bool allowZero = false,
    bool nonPositive = false,
    bool maxOne = false,
  }) {
    final t = AppLocalizations.of(context);
    final unit = switch (_fields[key]!) {
      _Conv.dim => ' (${dimUnit(units)})',
      _Conv.len => ' (${lengthUnit(units)})',
      _Conv.press => ' (${pressureUnit(units)})',
      _Conv.none => '',
    };
    return TextFormField(
      key: Key('purlin-$key'),
      controller: _ctrl[key],
      keyboardType: const TextInputType.numberWithOptions(
        decimal: true,
        signed: true,
      ),
      decoration: InputDecoration(labelText: '$label$unit'),
      onChanged: (_) => setState(() => _result = null),
      validator: (s) {
        final v = double.tryParse((s ?? '').trim());
        if (v == null) return t.requiredField;
        if (nonPositive) return v > 0 ? t.mustBeNonPositive : null;
        if (allowZero) return v < 0 ? t.mustBeNonNegative : null;
        if (maxOne && v > 1) return t.mustBeAtMostOne;
        return v <= 0 ? t.mustBePositive : null;
      },
    );
  }

  /// Fields in columns: three on a wide screen; on a phone, one per row
  /// (two when [short] labels fit).
  Widget _row(List<Widget> children, {bool short = false}) => LayoutBuilder(
    builder: (context, box) {
      final cols = box.maxWidth >= 600 ? 3 : (short ? 2 : 1);
      final w = (box.maxWidth - 12 * (cols - 1)) / cols;
      return Wrap(
        spacing: 12,
        children: [for (final c in children) SizedBox(width: w, child: c)],
      );
    },
  );

  Widget _body(
    BuildContext context,
    AppLocalizations t,
    ProjectEnvelope env,
    bool readOnly,
  ) {
    final doc = env.document;
    final units = doc.units;
    final theme = Theme.of(context);
    final roof = _surface == 'roof';
    final r = _result;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 960),
        child: Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text(t.purlinsIntro),
              const SizedBox(height: 4),
              Text(
                t.purlinScope,
                key: const Key('purlin-scope'),
                style: theme.textTheme.bodySmall?.copyWith(
                  color: StatusColors.warning,
                ),
              ),
              const SizedBox(height: 12),
              SegmentedButton<String>(
                key: const Key('purlin-surface'),
                segments: [
                  ButtonSegment(
                    value: 'roof',
                    label: Text(t.purlinRoof),
                    icon: const Icon(Icons.roofing),
                  ),
                  ButtonSegment(
                    value: 'wall',
                    label: Text(t.purlinWall, key: const Key('purlin-wall')),
                    icon: const Icon(Icons.view_week_outlined),
                  ),
                ],
                selected: {_surface},
                onSelectionChanged: _busy
                    ? null
                    : (s) => setState(() {
                        _surface = s.first;
                        _load(doc);
                      }),
              ),
              const SizedBox(height: 16),
              Text(t.section, style: theme.textTheme.titleMedium),
              Wrap(
                spacing: 12,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  SegmentedButton<String>(
                    key: const Key('purlin-kind'),
                    segments: [
                      ButtonSegment(
                        value: 'cf_lipped_c',
                        label: Text(t.cfLippedC),
                      ),
                      ButtonSegment(
                        value: 'cf_lipped_z',
                        label: Text(t.cfLippedZ),
                      ),
                    ],
                    selected: {_kind},
                    onSelectionChanged: (s) => setState(() {
                      _kind = s.first;
                      _result = null;
                    }),
                  ),
                  SizedBox(
                    width: 260,
                    child: DropdownButtonFormField<String>(
                      isExpanded: true,
                      key: const Key('purlin-material'),
                      initialValue: _material,
                      decoration: InputDecoration(labelText: t.material),
                      items: [
                        for (final e in _materials.entries)
                          DropdownMenuItem(value: e.key, child: Text(e.value)),
                      ],
                      onChanged: (v) => setState(() {
                        _material = v!;
                        _result = null;
                      }),
                    ),
                  ),
                ],
              ),
              _row([
                _field('D', t.cfDepth, units),
                _field('B', t.cfFlange, units),
                _field('lip', t.cfLip, units),
                _field('t', t.cfThickness, units),
                _field('R', t.cfRadius, units),
              ], short: true),
              const SizedBox(height: 16),
              _row([
                _field('span', t.fieldSpan, units),
                _field('spacing', t.purlinSpacing, units),
                if (roof)
                  _field('slope_deg', t.roofAngle, units, allowZero: true),
                DropdownButtonFormField<int>(
                  isExpanded: true,
                  key: const Key('purlin-bridging'),
                  initialValue: _bridging,
                  decoration: InputDecoration(labelText: t.bridgingLines),
                  items: [
                    for (var i = 0; i <= 4; i++)
                      DropdownMenuItem(value: i, child: Text('$i')),
                  ],
                  onChanged: (v) => setState(() {
                    _bridging = v!;
                    _result = null;
                  }),
                ),
              ]),
              const SizedBox(height: 16),
              Text(t.loadsUnfactored, style: theme.textTheme.titleMedium),
              _row([
                _field('dead_kpa', t.deadCladding, units, allowZero: true),
                if (roof)
                  _field('live_kpa', t.roofLive, units, allowZero: true),
                _field('wind_in_kpa', t.windToward, units, allowZero: true),
                _field('wind_out_kpa', t.windAway, units, nonPositive: true),
              ]),
              Align(
                alignment: AlignmentDirectional.centerStart,
                child: TextButton.icon(
                  key: const Key('btn-wind-cc'),
                  onPressed: _busy ? null : () => _windHelper(doc),
                  icon: const Icon(Icons.air),
                  label: Text(
                    _wind?['zone'] == null
                        ? t.windCcHelper
                        : '${t.windCcHelper} · ${t.windZone(_wind!['zone'] as String)}',
                  ),
                ),
              ),
              const SizedBox(height: 8),
              SwitchListTile(
                key: const Key('purlin-r-method'),
                contentPadding: EdgeInsets.zero,
                value: _rMethod,
                title: Text(t.rMethod),
                subtitle: Text(t.rMethodHelp),
                onChanged: (v) => setState(() {
                  _rMethod = v;
                  _result = null;
                }),
              ),
              _row([
                if (_rMethod)
                  _field(
                    'insulation_mm',
                    t.insulationThickness,
                    units,
                    allowZero: true,
                  ),
                if (roof)
                  _field('deflection_live', t.deflectionLimitLive, units),
                _field('deflection_wind', t.deflectionLimitWind, units),
                _field(
                  'wind_factor',
                  t.windDeflectionFactor,
                  units,
                  maxOne: true,
                ),
              ]),
              const SizedBox(height: 16),
              Wrap(
                spacing: 12,
                runSpacing: 8,
                children: [
                  FilledButton.icon(
                    key: const Key('btn-run-purlin'),
                    onPressed: _busy ? null : () => _run(doc),
                    icon: const Icon(Icons.fact_check_outlined),
                    label: Text(t.checkSection),
                  ),
                  OutlinedButton.icon(
                    key: const Key('btn-save-purlin'),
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
                  key: const Key('purlin-error'),
                  child: ListTile(
                    leading: const Icon(Icons.error, color: StatusColors.fail),
                    title: Text(_error!),
                  ),
                ),
              if (r != null) ..._results(context, t, units, r),
            ],
          ),
        ),
      ),
    );
  }

  // ------------------------------------------------------------- results

  String _checkLabel(AppLocalizations t, String name) => switch (name) {
    'flexure_in' => t.checkFlexureIn,
    'flexure_out' => t.checkFlexureOut,
    'shear' => t.checkShear,
    'bending_shear' => t.checkBendingShear,
    _ => t.checkDeflection,
  };

  String _amount(String key, double v, String units) {
    if (key.startsWith('M')) {
      return '${formatNumber(toDisplayMoment(v, units))} ${momentUnit(units)}';
    }
    if (key.startsWith('V')) {
      return '${formatNumber(toDisplayForce(v, units))} ${forceUnit(units)}';
    }
    return formatNumber(v);
  }

  String _demand(PurlinCheck c, double v, String units) => switch (c.name) {
    'flexure_in' || 'flexure_out' => _amount('M', v, units),
    'shear' => _amount('V', v, units),
    'deflection' => '${formatNumber(toDisplayDim(v, units))} ${dimUnit(units)}',
    _ => formatNumber(v),
  };

  List<Widget> _results(
    BuildContext context,
    AppLocalizations t,
    String units,
    PurlinResult r,
  ) {
    final theme = Theme.of(context);
    final color = switch (r.status) {
      'FAIL' => StatusColors.fail,
      'NOT_APPLICABLE' => StatusColors.notImplemented,
      _ => (r.ratio ?? 0) > 0.9 ? StatusColors.warning : StatusColors.pass,
    };
    final status = switch (r.status) {
      'PASS' => t.statusPass,
      'FAIL' => t.statusFail,
      _ => t.statusNotApplicable,
    };
    final b = r.buckling;
    String len(double? mm) => mm == null
        ? ''
        : ' (L = ${formatNumber(toDisplayDim(mm, units))} ${dimUnit(units)})';
    return [
      const SizedBox(height: 12),
      Card(
        key: const Key('purlin-result'),
        child: ListTile(
          leading: Icon(Icons.circle, color: color),
          title: Text(
            [
              status,
              if (r.ratio != null) r.ratio!.toStringAsFixed(3),
              if (r.governing != null) _checkLabel(t, r.governing!),
            ].join(' · '),
            style: theme.textTheme.titleMedium,
          ),
          subtitle: Text(r.label),
        ),
      ),
      for (final w in r.warnings)
        ListTile(
          dense: true,
          leading: const Icon(Icons.warning_amber, color: StatusColors.warning),
          title: Text(w),
        ),
      if (b.isNotEmpty)
        ListTile(
          key: const Key('purlin-buckling'),
          contentPadding: EdgeInsets.zero,
          title: Text(t.elasticBuckling),
          subtitle: Text(
            [
              if (b['Mcrl/My'] != null)
                'Mcrl/My = ${b['Mcrl/My']!.toStringAsFixed(2)}${len(b['Lcrl'])}',
              if (b['Mcrd/My'] != null)
                'Mcrd/My = ${b['Mcrd/My']!.toStringAsFixed(2)}${len(b['Lcrd'])}',
              if (b['My'] != null) 'My = ${_amount('M', b['My']!, units)}',
            ].join('\n'),
          ),
        ),
      for (final c in [...r.checks, ...r.deflections])
        ExpansionTile(
          key: Key('purlin-check-${c.name}-${c.combination}'),
          tilePadding: EdgeInsets.zero,
          title: Text(
            '${_checkLabel(t, c.name)}: ${c.ratio.toStringAsFixed(3)}',
            style: TextStyle(
              color: c.ratio > 1 ? StatusColors.fail : null,
              fontWeight: c.name == r.governing ? FontWeight.bold : null,
            ),
          ),
          subtitle: Text('${c.clause} · ${c.combination}'),
          children: [
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: Text(
                [
                  '${_demand(c, c.demand, units)} / '
                      '${_demand(c, c.capacity, units)}',
                  for (final e in c.details.entries)
                    '${e.key} = ${_amount(e.key, e.value, units)}',
                ].join('\n'),
                style: theme.textTheme.bodySmall,
              ),
            ),
          ],
        ),
      if (r.combinations.isNotEmpty)
        ExpansionTile(
          tilePadding: EdgeInsets.zero,
          title: Text(t.combinationsGroup),
          children: [
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: Text(
                r.combinations.join('\n'),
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

/// Inputs for ASCE 7-22 Chapter 30 pressures; pops the zone picked and the
/// wind inputs (engine units) to save with the purlin.
class _WindDialog extends ConsumerStatefulWidget {
  const _WindDialog({
    required this.surface,
    required this.units,
    required this.span,
    required this.spacing,
    required this.slope,
    required this.initial,
  });

  final String surface;
  final String units;
  final double span;
  final double spacing;
  final double? slope;
  final Map<String, dynamic>? initial;

  @override
  ConsumerState<_WindDialog> createState() => _WindDialogState();
}

class _WindDialogState extends ConsumerState<_WindDialog> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _v;
  late final TextEditingController _eave;
  late final TextEditingController _ridge;
  late final TextEditingController _angle;
  late String _exposure;
  late String _enclosure;
  bool _busy = false;
  String? _error;
  CCPressures? _result;

  @override
  void initState() {
    super.initState();
    final i = widget.initial ?? const {};
    final u = widget.units;
    String show(Object? v, double Function(double) f) =>
        v == null ? '' : formatNumber(f((v as num).toDouble()));
    _v = TextEditingController(text: show(i['v'], (x) => toDisplaySpeed(x, u)));
    _eave = TextEditingController(
      text: show(i['eave_height'], (x) => toDisplayLength(x, u)),
    );
    _ridge = TextEditingController(
      text: show(i['ridge_height'], (x) => toDisplayLength(x, u)),
    );
    _angle = TextEditingController(
      text: show(widget.slope ?? i['roof_angle'], (x) => x),
    );
    _exposure = i['exposure'] as String? ?? 'C';
    _enclosure = i['enclosure'] as String? ?? 'enclosed';
  }

  @override
  void dispose() {
    for (final c in [_v, _eave, _ridge, _angle]) {
      c.dispose();
    }
    super.dispose();
  }

  Map<String, dynamic> _inputs() {
    final u = widget.units;
    double p(TextEditingController c) => double.parse(c.text.trim());
    return {
      'v': fromDisplaySpeed(p(_v), u),
      'exposure': _exposure,
      'enclosure': _enclosure,
      'eave_height': fromDisplayLength(p(_eave), u),
      'ridge_height': fromDisplayLength(p(_ridge), u),
      'roof_angle': p(_angle),
    };
  }

  Future<void> _calculate() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await ref.read(apiClientProvider).windCC({
        ..._inputs(),
        'surface': widget.surface,
        'span': widget.span,
        'spacing': widget.spacing,
      });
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
    final u = widget.units;
    final theme = Theme.of(context);
    String? positive(String? s, {bool zero = false}) {
      final v = double.tryParse((s ?? '').trim());
      if (v == null) return t.requiredField;
      return v < 0 || (!zero && v == 0) ? t.mustBePositive : null;
    }

    Widget field(
      String key,
      TextEditingController c,
      String label, {
      bool zero = false,
    }) => TextFormField(
      key: Key('wind-cc-$key'),
      controller: c,
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      decoration: InputDecoration(labelText: label),
      validator: (s) => positive(s, zero: zero),
    );

    final r = _result;
    return AlertDialog(
      title: Text(t.windCcHelper),
      content: SizedBox(
        width: 480,
        child: Form(
          key: _formKey,
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(t.windCcHelp, style: theme.textTheme.bodySmall),
                field('v', _v, t.windSpeed(speedUnit(u))),
                DropdownButtonFormField<String>(
                  isExpanded: true,
                  key: const Key('wind-cc-exposure'),
                  initialValue: _exposure,
                  decoration: InputDecoration(labelText: t.exposure),
                  items: [
                    for (final e in ['B', 'C', 'D'])
                      DropdownMenuItem(value: e, child: Text(e)),
                  ],
                  onChanged: (v) => setState(() => _exposure = v!),
                ),
                DropdownButtonFormField<String>(
                  isExpanded: true,
                  key: const Key('wind-cc-enclosure'),
                  initialValue: _enclosure,
                  decoration: InputDecoration(labelText: t.enclosure),
                  items: [
                    DropdownMenuItem(
                      value: 'enclosed',
                      child: Text(t.enclosed),
                    ),
                    DropdownMenuItem(
                      value: 'partially_enclosed',
                      child: Text(t.partiallyEnclosed),
                    ),
                    DropdownMenuItem(
                      value: 'partially_open',
                      child: Text(t.partiallyOpen),
                    ),
                  ],
                  onChanged: (v) => setState(() => _enclosure = v!),
                ),
                field('eave', _eave, '${t.fieldEaveHeight} (${lengthUnit(u)})'),
                field(
                  'ridge',
                  _ridge,
                  '${t.fieldRidgeHeight} (${lengthUnit(u)})',
                ),
                field('angle', _angle, t.roofAngle, zero: true),
                const SizedBox(height: 8),
                FilledButton(
                  key: const Key('btn-wind-cc-calc'),
                  onPressed: _busy ? null : _calculate,
                  child: Text(t.calculatePressures),
                ),
                if (_busy) const LinearProgressIndicator(),
                if (_error != null)
                  Text(
                    _error!,
                    style: const TextStyle(color: StatusColors.fail),
                  ),
                if (r != null) ...[
                  const SizedBox(height: 8),
                  Text(
                    '${r.figure} · qh = ${formatNumber(toDisplayPressure(r.qh, u))} '
                    '${pressureUnit(u)} · A = ${formatNumber(r.areaM2)} m²',
                    style: theme.textTheme.bodySmall,
                  ),
                  for (final z in r.zones)
                    ListTile(
                      key: Key('wind-cc-zone-${z.zone}'),
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      title: Text(t.windZone(z.zone)),
                      subtitle: Text(
                        'GCp ${formatNumber(z.gcpPos)} / ${formatNumber(z.gcpNeg)} · '
                        '+${formatNumber(toDisplayPressure(z.pIn, u))} / '
                        '${formatNumber(toDisplayPressure(z.pOut, u))} '
                        '${pressureUnit(u)}',
                      ),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => Navigator.pop(context, (z, _inputs())),
                    ),
                  for (final n in r.notes)
                    Text(n, style: theme.textTheme.bodySmall),
                ],
              ],
            ),
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: Text(t.cancel),
        ),
      ],
    );
  }
}
