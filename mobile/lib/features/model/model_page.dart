import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../core/units.dart';
import '../../data/models.dart';
import '../../data/structural.dart';
import '../../l10n/app_localizations.dart';
import 'issue_list.dart';
import 'model_labels.dart';
import 'model_view.dart';
import 'view_projection.dart';

/// Structural model of a project: 2D/3D view, member details and the
/// engine's model check.
class ModelPage extends ConsumerStatefulWidget {
  const ModelPage({super.key, required this.projectId});

  final String projectId;

  @override
  ConsumerState<ModelPage> createState() => _ModelPageState();
}

class _ModelPageState extends ConsumerState<ModelPage> {
  int? _selected;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final project = ref.watch(projectProvider(widget.projectId));
    return Scaffold(
      appBar: AppBar(title: Text(t.structuralModel)),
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
    bool fromCache,
  ) {
    final doc = env.document;
    final model = doc.model;
    final units = doc.units;
    final base = '/projects/${widget.projectId}/model';
    final selected = model.members.where((m) => m.id == _selected).firstOrNull;
    final template = model.template;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 960),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(doc.name, style: Theme.of(context).textTheme.titleLarge),
            if (fromCache)
              Card(
                child: ListTile(
                  leading: const Icon(Icons.cloud_off),
                  title: Text(t.offlineCached),
                ),
              ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                FilledButton.icon(
                  key: const Key('btn-geometry'),
                  onPressed: fromCache
                      ? null
                      : () => context.go('$base/geometry'),
                  icon: const Icon(Icons.view_quilt_outlined),
                  label: Text(
                    model.isEmpty ? t.generateGeometry : t.regenerateGeometry,
                  ),
                ),
                if (!model.isEmpty)
                  FilledButton.tonalIcon(
                    key: const Key('btn-loads'),
                    onPressed: () => context.go('$base/loads'),
                    icon: const Icon(Icons.south),
                    label: Text(t.loadsCount(model.loadCases.length)),
                  ),
                if (!model.isEmpty)
                  FilledButton.tonalIcon(
                    key: const Key('btn-assign'),
                    onPressed: fromCache
                        ? null
                        : () => context.go('$base/assign'),
                    icon: const Icon(Icons.table_chart_outlined),
                    label: Text(t.sectionsAndMaterials),
                  ),
                if (!model.isEmpty)
                  FilledButton.tonalIcon(
                    key: const Key('btn-analysis'),
                    onPressed: fromCache || model.loadCases.isEmpty
                        ? null
                        : () => context.go('$base/analysis'),
                    icon: const Icon(Icons.analytics_outlined),
                    label: Text(t.analysis),
                  ),
                if (!model.isEmpty)
                  FilledButton.tonalIcon(
                    key: const Key('btn-design'),
                    onPressed: fromCache || model.combinations.isEmpty
                        ? null
                        : () => context.go('$base/design'),
                    icon: const Icon(Icons.fact_check_outlined),
                    label: Text(t.design),
                  ),
              ],
            ),
            const SizedBox(height: 12),
            if (model.isEmpty)
              Card(
                child: ListTile(
                  key: const Key('model-empty'),
                  leading: const Icon(Icons.info_outline),
                  title: Text(t.noGeometry),
                  subtitle: Text(t.noGeometryHelp),
                ),
              )
            else ...[
              Text(
                [
                  if (template != null)
                    templateLabel(t, template['name'] as String),
                  model.plane == 'XZ' ? t.plane2d : t.plane3d,
                  t.modelCounts(
                    model.nodes.length,
                    model.members.length,
                    model.supports.length,
                  ),
                ].join(' · '),
                key: const Key('model-summary'),
              ),
              const SizedBox(height: 8),
              ModelView(
                model: model,
                selected: _selected,
                height: 420,
                onSelect: (m) => setState(() => _selected = m?.id),
              ),
              RoleLegend(model: model),
              if (selected != null)
                _MemberCard(model: model, member: selected, units: units),
              const SizedBox(height: 16),
              Text(
                t.modelCheck,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              if (fromCache)
                Text(t.modelCheckOffline)
              else
                ref
                    .watch(modelCheckProvider((widget.projectId, env.version)))
                    .when(
                      loading: () => const LinearProgressIndicator(),
                      error: (e, _) => Text(t.errorPrefix(e.toString())),
                      data: (issues) => IssueList(
                        issues: issues,
                        onAssign: () => context.go('$base/assign'),
                      ),
                    ),
            ],
          ],
        ),
      ),
    );
  }
}

class _MemberCard extends StatelessWidget {
  const _MemberCard({
    required this.model,
    required this.member,
    required this.units,
  });

  final StructuralModel model;
  final ModelMember member;
  final String units;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final section = model.sectionById(member.section);
    final len = toDisplayLength(memberLength(model, member), units);
    return Card(
      key: const Key('member-card'),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Wrap(
          spacing: 24,
          runSpacing: 4,
          children: [
            Text(
              '${t.member} ${member.id}',
              style: Theme.of(context).textTheme.titleSmall,
            ),
            Text(roleLabel(t, member.role)),
            Text('${t.nodes}: ${member.nodeI} → ${member.nodeJ}'),
            Text('${t.lengthLabel}: ${formatNumber(len)} ${lengthUnit(units)}'),
            Text(
              '${t.section}: ${section == null ? t.notAssigned : sectionLabel(section)}',
            ),
            Text('${t.material}: ${member.material ?? t.notAssigned}'),
            Text(member.element == 'truss' ? t.elementTruss : t.elementFrame),
          ],
        ),
      ),
    );
  }
}
