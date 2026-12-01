import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/settings.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/units.dart';
import '../../core/widgets/feedback.dart';
import '../../data/structural.dart';
import '../../l10n/app_localizations.dart';

typedef _SearchKey = (String source, String family, String query);

final _searchProvider = FutureProvider.autoDispose
    .family<List<SectionProps>, _SearchKey>(
      (ref, k) => ref
          .watch(apiClientProvider)
          .searchSections(k.$1, family: k.$2, query: k.$3, limit: 300),
    );

/// Browse the section catalogues and calculate built-up and cold-formed
/// sections. With [pick] set, choosing a section pops the route with its
/// project section definition (without an id).
class SectionBrowserPage extends ConsumerStatefulWidget {
  const SectionBrowserPage({super.key, this.pick = false, this.units});

  final bool pick;
  final String? units;

  @override
  ConsumerState<SectionBrowserPage> createState() => _SectionBrowserPageState();
}

class _SectionBrowserPageState extends ConsumerState<SectionBrowserPage> {
  String? _family;
  String _query = '';

  String get _units => widget.units ?? ref.read(settingsProvider).defaultUnits;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final families = ref.watch(sectionFamiliesProvider);
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.pick ? t.chooseSection : t.sectionDatabase),
      ),
      body: families.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(t.errorPrefix(e.toString())),
              TextButton(
                onPressed: () => ref.invalidate(sectionFamiliesProvider),
                child: Text(t.retry),
              ),
            ],
          ),
        ),
        data: (fams) {
          final family =
              fams.where((f) => f.key == _family).firstOrNull ??
              fams.where((f) => f.available).firstOrNull;
          if (family == null) return Center(child: Text(t.noSectionSources));
          return Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 820),
              child: Column(
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
                    child: DropdownButtonFormField<String>(
                      key: const Key('family-choice'),
                      initialValue: family.key,
                      isExpanded: true,
                      decoration: InputDecoration(labelText: t.sectionFamily),
                      items: [
                        for (final f in fams)
                          DropdownMenuItem(
                            value: f.key,
                            enabled: f.available,
                            child: Text(
                              f.available
                                  ? f.name
                                  : '${f.name} · ${t.notImported}',
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                      ],
                      onChanged: (v) => setState(() {
                        _family = v;
                        _query = '';
                      }),
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Text(
                      family.note,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
                  Expanded(
                    child: family.source == 'calculated'
                        ? _CalculatedSectionForm(
                            key: ValueKey(family.key),
                            family: family.key,
                            units: _units,
                            pick: widget.pick,
                          )
                        : _CatalogueList(
                            family: family,
                            query: _query,
                            units: _units,
                            pick: widget.pick,
                            onQuery: (q) => setState(() => _query = q),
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

class _CatalogueList extends ConsumerWidget {
  const _CatalogueList({
    required this.family,
    required this.query,
    required this.units,
    required this.pick,
    required this.onQuery,
  });

  final SectionFamily family;
  final String query;
  final String units;
  final bool pick;
  final ValueChanged<String> onQuery;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final results = ref.watch(
      _searchProvider((family.source, family.key, query)),
    );
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: TextField(
            key: const Key('section-search'),
            decoration: InputDecoration(
              prefixIcon: const Icon(Icons.search),
              labelText: t.searchSections,
            ),
            onSubmitted: onQuery,
            onChanged: (v) {
              if (v.isEmpty || v.length >= 2) onQuery(v);
            },
          ),
        ),
        Expanded(
          child: results.when(
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (e, _) => Center(child: Text(t.errorPrefix(e.toString()))),
            data: (items) => items.isEmpty
                ? Center(child: Text(t.noSectionsFound))
                : ListView.builder(
                    itemCount: items.length,
                    itemBuilder: (context, i) {
                      final p = items[i];
                      final w = p['weight_per_m'];
                      return ListTile(
                        key: Key('section-${p.designation}'),
                        title: Text(p.designation),
                        subtitle: Text(
                          [
                            if (w != null)
                              '${formatNumber(sectionPropertyFormats.first.convert(w, units))} ${sectionPropertyFormats.first.unit(units)}',
                            'd ${formatNumber(toDisplayDim(p['d'] ?? 0, units))} ${dimUnit(units)}',
                          ].join(' · '),
                        ),
                        trailing: const Icon(Icons.chevron_right),
                        onTap: () => showSectionDetails(
                          context,
                          p,
                          units,
                          onUse: pick
                              ? () => context.pop({
                                  'kind': family.source,
                                  'designation': p.designation,
                                })
                              : null,
                        ),
                      );
                    },
                  ),
          ),
        ),
      ],
    );
  }
}

/// Opens the property sheet for [p]. [onUse] adds a "Use this section" button.
Future<void> showSectionDetails(
  BuildContext context,
  SectionProps p,
  String units, {
  VoidCallback? onUse,
}) {
  final t = AppLocalizations.of(context);
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (sheet) => DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.7,
      builder: (context, controller) => ListView(
        controller: controller,
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
        children: [
          Text(p.designation, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 4),
          SectionPropertyTable(props: p, units: units),
          if (onUse != null) ...[
            const SizedBox(height: 12),
            FilledButton.icon(
              key: const Key('btn-use-section'),
              onPressed: () {
                Navigator.pop(sheet);
                onUse();
              },
              icon: const Icon(Icons.check),
              label: Text(t.useSection),
            ),
          ],
        ],
      ),
    ),
  );
}

class SectionPropertyTable extends StatelessWidget {
  const SectionPropertyTable({
    super.key,
    required this.props,
    required this.units,
  });

  final SectionProps props;
  final String units;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final style = Theme.of(context).textTheme.bodyMedium;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(
              props.validated ? Icons.verified : Icons.report,
              size: 16,
              color: props.validated ? StatusColors.pass : StatusColors.warning,
            ),
            const SizedBox(width: 4),
            Expanded(
              child: Text(
                '${props.validated ? t.sourceLabel : t.notValidated}: ${props.source}',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Table(
          columnWidths: const {
            0: FlexColumnWidth(2),
            1: FlexColumnWidth(3),
            2: FlexColumnWidth(1.4),
          },
          children: [
            for (final f in sectionPropertyFormats)
              if (props[f.key] != null)
                TableRow(
                  children: [
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 3),
                      child: Text(f.label, style: style),
                    ),
                    Text(
                      formatNumber(f.convert(props[f.key]!, units)),
                      key: Key('prop-${f.key}'),
                      textAlign: TextAlign.end,
                      style: style,
                    ),
                    Padding(
                      padding: const EdgeInsetsDirectional.only(start: 8),
                      child: Text(
                        f.unit(units),
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ),
                  ],
                ),
          ],
        ),
      ],
    );
  }
}

class _CalculatedSectionForm extends ConsumerStatefulWidget {
  const _CalculatedSectionForm({
    super.key,
    required this.family,
    required this.units,
    required this.pick,
  });

  final String family; // BUILT_UP_I | CF_LIPPED_C | CF_LIPPED_Z
  final String units;
  final bool pick;

  @override
  ConsumerState<_CalculatedSectionForm> createState() =>
      _CalculatedSectionFormState();
}

class _CalculatedSectionFormState
    extends ConsumerState<_CalculatedSectionForm> {
  final _formKey = GlobalKey<FormState>();
  final Map<String, double> _mm = {};
  SectionProps? _props;
  Map<String, dynamic>? _def;
  bool _busy = false;

  bool get _builtUp => widget.family == 'BUILT_UP_I';

  // Defaults in mm.
  Map<String, double> get _defaults => _builtUp
      ? {
          'd': 600,
          'bf_top': 200,
          'tf_top': 12,
          'bf_bot': 200,
          'tf_bot': 12,
          'tw': 8,
        }
      : {'D': 200, 'B': 70, 'lip': 20, 't': 2, 'R': 3};

  String _label(AppLocalizations t, String k) => switch (k) {
    'd' || 'D' => t.dimDepth,
    'bf_top' => t.dimTopFlangeWidth,
    'tf_top' => t.dimTopFlangeThickness,
    'bf_bot' => t.dimBottomFlangeWidth,
    'tf_bot' => t.dimBottomFlangeThickness,
    'tw' => t.dimWebThickness,
    'B' => t.dimFlangeWidth,
    'lip' => t.dimLip,
    't' => t.dimThickness,
    'R' => t.dimInsideRadius,
    _ => k,
  };

  Future<void> _calculate() async {
    final t = AppLocalizations.of(context);
    if (!_formKey.currentState!.validate()) return;
    _formKey.currentState!.save();
    final def = <String, dynamic>{
      'kind': switch (widget.family) {
        'BUILT_UP_I' => 'built_up_i',
        'CF_LIPPED_C' => 'cf_lipped_c',
        _ => 'cf_lipped_z',
      },
      ..._mm,
    };
    setState(() => _busy = true);
    try {
      final p = await ref.read(apiClientProvider).sectionProperties({
        ...def,
        'id': 'preview',
      });
      if (mounted) {
        setState(() {
          _props = p;
          _def = def;
        });
      }
    } on ApiException catch (e) {
      if (mounted) showMessage(context, t.errorPrefix(e.message), error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final u = dimUnit(widget.units);
    return Form(
      key: _formKey,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (!_builtUp)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(
                t.coldFormedNote,
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ),
          for (final e in _defaults.entries)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: TextFormField(
                key: Key('dim-${e.key}'),
                initialValue: formatNumber(toDisplayDim(e.value, widget.units)),
                decoration: InputDecoration(
                  labelText: '${_label(t, e.key)} ($u)',
                ),
                keyboardType: const TextInputType.numberWithOptions(
                  decimal: true,
                ),
                validator: (s) {
                  final v = double.tryParse(s?.trim() ?? '');
                  if (v == null) return t.invalidNumber;
                  if (v <= 0 && !(e.key == 'lip')) return t.mustBePositive;
                  return null;
                },
                onChanged: (_) =>
                    _props == null ? null : setState(() => _props = null),
                onSaved: (s) => _mm[e.key] = fromDisplayDim(
                  double.parse(s!.trim()),
                  widget.units,
                ),
              ),
            ),
          FilledButton.tonalIcon(
            key: const Key('btn-calc-section'),
            onPressed: _busy ? null : _calculate,
            icon: const Icon(Icons.calculate),
            label: Text(t.calculateProperties),
          ),
          if (_props != null) ...[
            const SizedBox(height: 16),
            SectionPropertyTable(props: _props!, units: widget.units),
            if (widget.pick) ...[
              const SizedBox(height: 12),
              FilledButton.icon(
                key: const Key('btn-use-section'),
                onPressed: () => context.pop(_def),
                icon: const Icon(Icons.check),
                label: Text(t.useSection),
              ),
            ],
          ],
        ],
      ),
    );
  }
}
