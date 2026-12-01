import 'package:material_ui/material_ui.dart';

import '../../core/units.dart';
import '../../data/models.dart';
import '../../l10n/app_localizations.dart';

enum LoadGenerator {
  area(Icons.layers_outlined),
  roofLive(Icons.groups_outlined),
  wind(Icons.air),
  seismic(Icons.vibration);

  const LoadGenerator(this.icon);

  final IconData icon;

  String label(AppLocalizations t) => switch (this) {
    area => t.addAreaLoad,
    roofLive => t.addRoofLive,
    wind => t.addWind,
    seismic => t.addSeismic,
  };

  /// Generators that return several load cases at once.
  bool get many => this == wind;
}

class LoadRequest {
  LoadRequest(this.endpoint, this.body);

  final String endpoint;
  final Map<String, dynamic> body;
}

class CombinationChoice {
  CombinationChoice({required this.liveReduced, required this.rho});

  final bool liveReduced;
  final double rho;
}

bool _singleFrame(ProjectDocument doc) =>
    doc.model.nodes.map((n) => n.y.toStringAsFixed(3)).toSet().length == 1;

/// Shows the input form for [generator]; returns the API request or null.
Future<LoadRequest?> showLoadForm(
  BuildContext context,
  LoadGenerator generator,
  ProjectDocument doc,
) => showDialog<LoadRequest>(
  context: context,
  builder: (_) => _LoadFormDialog(generator: generator, doc: doc),
);

class _LoadFormDialog extends StatefulWidget {
  const _LoadFormDialog({required this.generator, required this.doc});

  final LoadGenerator generator;
  final ProjectDocument doc;

  @override
  State<_LoadFormDialog> createState() => _LoadFormDialogState();
}

class _LoadFormDialogState extends State<_LoadFormDialog> {
  final _formKey = GlobalKey<FormState>();
  final Map<String, Object?> _v = {};
  late final _caseCtl = TextEditingController(text: _caseId);
  late String _caseId = switch (widget.generator) {
    LoadGenerator.area => 'D',
    LoadGenerator.roofLive => 'Lr',
    LoadGenerator.wind => 'W',
    LoadGenerator.seismic => 'EX',
  };
  String _type = 'D';
  bool _projected = false;
  bool _reduce = true;
  bool _selfWeight = true;
  bool _memberSelfWeight = true;
  String _direction = 'X';
  String _periodType = 'steel_moment_frame';
  String _exposure = 'C';
  String _enclosure = 'enclosed';
  bool _endFrame = false;
  bool _minimumWind = true;
  late final Set<String> _deadCases = {
    for (final c in widget.doc.model.loadCases)
      if (c.type == 'D') c.id,
  };

  @override
  void dispose() {
    _caseCtl.dispose();
    super.dispose();
  }

  String get _units => widget.doc.units;
  bool get _single => _singleFrame(widget.doc);

  Widget _num(
    String key,
    String label, {
    String? help,
    double? initial,
    bool allowZero = false,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: TextFormField(
      key: Key('load-$key'),
      initialValue: initial == null ? null : formatNumber(initial),
      decoration: InputDecoration(
        labelText: label,
        helperText: help,
        helperMaxLines: 3,
      ),
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      validator: (s) {
        final v = double.tryParse(s?.trim() ?? '');
        final t = AppLocalizations.of(context);
        if (v == null) return t.invalidNumber;
        if (v < 0 || (!allowZero && v == 0)) return t.mustBePositive;
        return null;
      },
      onSaved: (s) => _v[key] = double.parse(s!.trim()),
    ),
  );

  Widget _widthField(AppLocalizations t) => _num(
    'single_width',
    '${t.tributaryWidth} (${lengthUnit(_units)})',
    help: t.tributaryWidthHelp,
  );

  void _submit() {
    if (!_formKey.currentState!.validate()) return;
    _formKey.currentState!.save();
    double? width() => _single
        ? fromDisplayLength(_v['single_width']! as double, _units)
        : null;
    final request = switch (widget.generator) {
      LoadGenerator.area => LoadRequest('area', {
        'case_id': _caseId,
        'name': _v['name'] ?? '',
        'type': _type,
        'q_kPa': fromDisplayPressure(_v['q']! as double, _units),
        'projected': _projected,
        'single_width': ?width(),
        'self_weight': _type == 'D' && _memberSelfWeight,
      }),
      LoadGenerator.roofLive => LoadRequest('roof-live', {
        'case_id': _caseId,
        'reduce': _reduce,
        'single_width': ?width(),
      }),
      LoadGenerator.wind => LoadRequest('wind/low-rise', {
        'case_prefix': _caseId,
        'v': fromDisplaySpeed(_v['v']! as double, _units),
        'exposure': _exposure,
        'enclosure': _enclosure,
        'kzt': _v['kzt'],
        'ground_elevation_m': ?_v['elevation'],
        'single_width': ?width(),
        if (_single)
          'building_length': fromDisplayLength(
            _v['building_length']! as double,
            _units,
          ),
        if (_single) 'end_frame': _endFrame,
        'include_minimum': _minimumWind,
      }),
      LoadGenerator.seismic => LoadRequest('seismic-elf', {
        'case_id': _caseId,
        'direction': _direction,
        'sds': _v['sds'],
        'sd1': _v['sd1'],
        's1': _v['s1'],
        'tl': _v['tl'],
        'r': _v['r'],
        'risk_category': widget.doc.riskCategory,
        'period_type': _periodType,
        'dead_cases': _deadCases.toList(),
        'include_self_weight': _selfWeight,
      }),
    };
    Navigator.pop(context, request);
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final deadIds = [
      for (final c in widget.doc.model.loadCases)
        if (c.type == 'D') c.id,
    ];
    final fields = <Widget>[
      Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: TextFormField(
          key: const Key('load-case-id'),
          controller: _caseCtl,
          decoration: InputDecoration(labelText: t.loadCaseId),
          validator: (s) =>
              RegExp(
                widget.generator.many
                    ? r'^[A-Za-z]{1,6}$'
                    : r'^[A-Za-z0-9_.+-]{1,20}$',
              ).hasMatch(s?.trim() ?? '')
              ? null
              : t.invalidCaseId,
          onSaved: (s) => _caseId = s!.trim(),
        ),
      ),
      ...switch (widget.generator) {
        LoadGenerator.area => [
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: TextFormField(
              key: const Key('load-name'),
              decoration: InputDecoration(
                labelText: t.loadCaseName,
                helperText: t.loadCaseNameHelp,
              ),
              onSaved: (s) => _v['name'] = s?.trim() ?? '',
            ),
          ),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: DropdownButtonFormField<String>(
              key: const Key('load-type'),
              initialValue: _type,
              decoration: InputDecoration(labelText: t.loadType),
              items: [
                for (final (k, label) in [
                  ('D', t.typeDead),
                  ('L', t.typeLive),
                  ('Lr', t.typeRoofLive),
                ])
                  DropdownMenuItem(value: k, child: Text(label)),
              ],
              onChanged: (v) => setState(() => _type = v!),
            ),
          ),
          _num(
            'q',
            '${t.areaLoad} (${pressureUnit(_units)})',
            help: t.areaLoadHelp,
          ),
          SwitchListTile(
            key: const Key('load-projected'),
            contentPadding: EdgeInsets.zero,
            title: Text(t.perHorizontalArea),
            subtitle: Text(t.perHorizontalAreaHelp),
            value: _projected,
            onChanged: (v) => setState(() => _projected = v),
          ),
          if (_type == 'D')
            SwitchListTile(
              key: const Key('load-member-self-weight'),
              contentPadding: EdgeInsets.zero,
              title: Text(t.includeMemberSelfWeight),
              subtitle: Text(t.includeMemberSelfWeightHelp),
              value: _memberSelfWeight,
              onChanged: (v) => setState(() => _memberSelfWeight = v),
            ),
          if (_single) _widthField(t),
        ],
        LoadGenerator.roofLive => [
          Text(t.roofLiveHelp, style: Theme.of(context).textTheme.bodySmall),
          SwitchListTile(
            key: const Key('load-reduce'),
            contentPadding: EdgeInsets.zero,
            title: Text(t.applyReduction),
            value: _reduce,
            onChanged: (v) => setState(() => _reduce = v),
          ),
          if (_single) _widthField(t),
        ],
        LoadGenerator.wind => [
          Text(t.windHelp, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 8),
          _num('v', t.windSpeed(speedUnit(_units))),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: DropdownButtonFormField<String>(
              key: const Key('load-exposure'),
              initialValue: _exposure,
              decoration: InputDecoration(labelText: t.exposure),
              items: [
                for (final e in const ['B', 'C', 'D'])
                  DropdownMenuItem(value: e, child: Text(e)),
              ],
              onChanged: (v) => setState(() => _exposure = v!),
            ),
          ),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: DropdownButtonFormField<String>(
              key: const Key('load-enclosure'),
              initialValue: _enclosure,
              isExpanded: true,
              decoration: InputDecoration(labelText: t.enclosure),
              items: [
                DropdownMenuItem(value: 'enclosed', child: Text(t.enclosed)),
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
          ),
          _num('kzt', t.kzt, initial: 1),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: TextFormField(
              key: const Key('load-elevation'),
              decoration: InputDecoration(
                labelText: t.groundElevation,
                helperText: t.groundElevationHelp,
              ),
              keyboardType: const TextInputType.numberWithOptions(
                decimal: true,
                signed: true,
              ),
              validator: (s) =>
                  (s == null ||
                      s.trim().isEmpty ||
                      double.tryParse(s.trim()) != null)
                  ? null
                  : t.invalidNumber,
              onSaved: (s) {
                final v = double.tryParse(s?.trim() ?? '');
                if (v == null) {
                  _v.remove('elevation');
                } else {
                  _v['elevation'] = v;
                }
              },
            ),
          ),
          if (_single) ...[
            _widthField(t),
            _num(
              'building_length',
              '${t.buildingLength} (${lengthUnit(_units)})',
            ),
            SwitchListTile(
              key: const Key('load-end-frame'),
              contentPadding: EdgeInsets.zero,
              title: Text(t.endFrame),
              value: _endFrame,
              onChanged: (v) => setState(() => _endFrame = v),
            ),
          ],
          SwitchListTile(
            key: const Key('load-min-wind'),
            contentPadding: EdgeInsets.zero,
            title: Text(t.includeMinimumWind),
            value: _minimumWind,
            onChanged: (v) => setState(() => _minimumWind = v),
          ),
        ],
        LoadGenerator.seismic => [
          Text(t.seismicHelp, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 8),
          if (widget.doc.model.plane == '3D')
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'X', label: Text('X')),
                  ButtonSegment(value: 'Y', label: Text('Y')),
                ],
                selected: {_direction},
                onSelectionChanged: (s) => setState(() {
                  _direction = s.first;
                  if (_caseCtl.text == 'EX' || _caseCtl.text == 'EY') {
                    _caseCtl.text = 'E$_direction';
                  }
                }),
              ),
            ),
          _num('sds', 'SDS (g)'),
          _num('sd1', 'SD1 (g)'),
          _num('s1', 'S1 (g)', allowZero: true),
          _num('tl', 'TL (s)', initial: 8),
          _num('r', t.responseFactor, help: t.responseFactorHelp),
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: DropdownButtonFormField<String>(
              key: const Key('load-period-type'),
              initialValue: _periodType,
              isExpanded: true,
              decoration: InputDecoration(labelText: t.periodType),
              items: [
                DropdownMenuItem(
                  value: 'steel_moment_frame',
                  child: Text(t.periodMomentFrame),
                ),
                DropdownMenuItem(
                  value: 'steel_ebf_brbf',
                  child: Text(t.periodEbf),
                ),
                DropdownMenuItem(value: 'other', child: Text(t.periodOther)),
              ],
              onChanged: (v) => setState(() => _periodType = v!),
            ),
          ),
          Text(t.seismicWeight, style: Theme.of(context).textTheme.titleSmall),
          SwitchListTile(
            key: const Key('load-self-weight'),
            contentPadding: EdgeInsets.zero,
            title: Text(t.includeSelfWeight),
            value: _selfWeight,
            onChanged: (v) => setState(() => _selfWeight = v),
          ),
          Wrap(
            spacing: 8,
            children: [
              for (final id in deadIds)
                FilterChip(
                  label: Text(id),
                  selected: _deadCases.contains(id),
                  onSelected: (s) => setState(
                    () => s ? _deadCases.add(id) : _deadCases.remove(id),
                  ),
                ),
            ],
          ),
          Text(
            t.riskCategoryUsed(widget.doc.riskCategory),
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      },
    ];
    return AlertDialog(
      title: Text(widget.generator.label(t)),
      content: SizedBox(
        width: 480,
        child: Form(
          key: _formKey,
          child: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: fields,
            ),
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: Text(t.cancel),
        ),
        FilledButton(
          key: const Key('btn-load-ok'),
          onPressed: _submit,
          child: Text(t.create),
        ),
      ],
    );
  }
}

Future<CombinationChoice?> showCombinationForm(
  BuildContext context, {
  required bool hasSeismic,
  required bool hasLive,
}) => showDialog<CombinationChoice>(
  context: context,
  builder: (context) {
    var reduced = false;
    var rho = 1.0;
    final t = AppLocalizations.of(context);
    return StatefulBuilder(
      builder: (context, setState) => AlertDialog(
        title: Text(t.generateCombinations),
        content: SizedBox(
          width: 480,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                t.combinationsHelp,
                style: Theme.of(context).textTheme.bodySmall,
              ),
              if (hasLive)
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(t.liveFactorReduced),
                  subtitle: Text(t.liveFactorReducedHelp),
                  value: reduced,
                  onChanged: (v) => setState(() => reduced = v),
                ),
              if (hasSeismic)
                DropdownButtonFormField<double>(
                  initialValue: rho,
                  decoration: InputDecoration(labelText: t.redundancyFactor),
                  items: const [
                    DropdownMenuItem(value: 1.0, child: Text('ρ = 1.0')),
                    DropdownMenuItem(value: 1.3, child: Text('ρ = 1.3')),
                  ],
                  onChanged: (v) => setState(() => rho = v!),
                ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t.cancel),
          ),
          FilledButton(
            key: const Key('btn-combine-ok'),
            onPressed: () => Navigator.pop(
              context,
              CombinationChoice(liveReduced: reduced, rho: rho),
            ),
            child: Text(t.generateCombinations),
          ),
        ],
      ),
    );
  },
);
