import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/widgets/engine_status.dart';
import '../../core/widgets/feedback.dart';
import '../../data/models.dart';
import '../../l10n/app_localizations.dart';
import 'project_actions.dart';
import 'project_form.dart';

/// Workflow steps (section 13 of the product brief) with the phase that
/// implements each one (all 13 steps exist after Phase 8). Step 5: base supports
/// are set by the geometry templates.
const _workflowPhases = <int>[1, 2, 2, 2, 6, 3, 3, 4, 4, 5, 6, 7, 8];
const _implementedPhase = 8;

class ProjectDetailPage extends ConsumerWidget {
  const ProjectDetailPage({super.key, required this.projectId});

  final String projectId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final project = ref.watch(projectProvider(projectId));
    return project.when(
      loading: () => Scaffold(
        appBar: AppBar(),
        body: const Center(child: CircularProgressIndicator()),
      ),
      error: (e, _) => Scaffold(
        appBar: AppBar(),
        body: Center(child: Text(t.errorPrefix(e.toString()))),
      ),
      data: (loaded) => _ProjectView(
        key: ValueKey('${loaded.value.document.id}-${loaded.value.version}'),
        envelope: loaded.value,
        fromCache: loaded.fromCache,
      ),
    );
  }
}

class _ProjectView extends ConsumerStatefulWidget {
  const _ProjectView({
    super.key,
    required this.envelope,
    required this.fromCache,
  });

  final ProjectEnvelope envelope;
  final bool fromCache;

  @override
  ConsumerState<_ProjectView> createState() => _ProjectViewState();
}

class _ProjectViewState extends ConsumerState<_ProjectView> {
  final _formKey = GlobalKey<FormState>();
  late final ProjectFormValues _values;
  bool _busy = false;

  ProjectDocument get _doc => widget.envelope.document;

  @override
  void initState() {
    super.initState();
    _values = ProjectFormValues(
      name: _doc.name,
      location: _doc.location,
      client: _doc.client,
      engineer: _doc.engineer,
      description: _doc.description,
      buildingType: _doc.buildingType,
      riskCategory: _doc.riskCategory,
      method: _doc.method,
      units: _doc.units,
    );
  }

  Future<void> _save() async {
    final t = AppLocalizations.of(context);
    if (!_formKey.currentState!.validate()) return;
    _formKey.currentState!.save();
    final updated = _doc
        .withProjectInfo({
          'name': _values.name,
          'location': _values.location,
          'client': _values.client,
          'engineer': _values.engineer,
          'description': _values.description,
          'building_type': _values.buildingType,
          'risk_category': _values.riskCategory,
        })
        .withCodes(method: _values.method)
        .withUnits(_values.units);
    setState(() => _busy = true);
    try {
      await ref
          .read(projectRepositoryProvider)
          .save(updated, expectedVersion: widget.envelope.version);
      ref.invalidate(projectListProvider);
      ref.invalidate(projectProvider(_doc.id));
      if (mounted) showMessage(context, t.projectSaved);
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

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final steps = [
      t.step1,
      t.step2,
      t.step3,
      t.step4,
      t.step5,
      t.step6,
      t.step7,
      t.step8,
      t.step9,
      t.step10,
      t.step11,
      t.step12,
      t.step13,
    ];
    final editable = !widget.fromCache;
    return Scaffold(
      appBar: AppBar(
        title: Text(_doc.name),
        actions: [
          if (editable)
            PopupMenuButton<String>(
              onSelected: (a) => switch (a) {
                'duplicate' => duplicateProjectFlow(context, ref, _doc.id),
                'export' => exportProjectFlow(context, ref, _doc.id, _doc.name),
                _ => archiveProjectFlow(context, ref, _doc.id, !_doc.archived),
              },
              itemBuilder: (_) => [
                PopupMenuItem(value: 'duplicate', child: Text(t.duplicate)),
                PopupMenuItem(value: 'export', child: Text(t.export)),
                PopupMenuItem(
                  value: 'archive',
                  child: Text(_doc.archived ? t.unarchive : t.archive),
                ),
              ],
            ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 720),
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              if (widget.fromCache)
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.cloud_off),
                    title: Text(t.offlineCached),
                  ),
                ),
              if (_doc.archived)
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.archive),
                    title: Text(t.archived),
                  ),
                ),
              Text(
                '${t.revision} ${_doc.revision} · schema ${_doc.schemaVersion}',
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 12),
              ProjectForm(
                formKey: _formKey,
                values: _values,
                codesLabel: '${_doc.steelCode} + ${_doc.loadCode}',
                enabled: editable,
              ),
              const SizedBox(height: 16),
              if (editable)
                FilledButton.icon(
                  key: const Key('btn-save'),
                  onPressed: _busy ? null : _save,
                  icon: const Icon(Icons.save),
                  label: Text(t.save),
                ),
              const SizedBox(height: 24),
              Card(
                child: ListTile(
                  key: const Key('open-model'),
                  leading: const Icon(Icons.view_in_ar),
                  title: Text(t.structuralModel),
                  subtitle: Text(
                    _doc.model.isEmpty
                        ? t.noGeometry
                        : t.modelCounts(
                            _doc.model.nodes.length,
                            _doc.model.members.length,
                            _doc.model.supports.length,
                          ),
                  ),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => context.go('/projects/${_doc.id}/model'),
                ),
              ),
              Card(
                child: ListTile(
                  key: const Key('open-purlins'),
                  leading: const Icon(Icons.horizontal_rule),
                  title: Text(t.purlins),
                  subtitle: Text(t.purlinsSubtitle),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => context.go('/projects/${_doc.id}/purlins'),
                ),
              ),
              Card(
                child: ListTile(
                  key: const Key('open-connections'),
                  leading: const Icon(Icons.hub_outlined),
                  title: Text(t.connections),
                  subtitle: Text(t.connectionsSubtitle),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => context.go('/projects/${_doc.id}/connections'),
                ),
              ),
              Card(
                child: ListTile(
                  key: const Key('open-drawings'),
                  leading: const Icon(Icons.architecture),
                  title: Text(t.drawings),
                  subtitle: Text(t.drawingsSubtitle),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => context.go('/projects/${_doc.id}/drawings'),
                ),
              ),
              Card(
                child: ListTile(
                  key: const Key('open-reports'),
                  leading: const Icon(Icons.picture_as_pdf_outlined),
                  title: Text(t.reports),
                  subtitle: Text(t.reportsSubtitle),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => context.go('/projects/${_doc.id}/reports'),
                ),
              ),
              const SizedBox(height: 16),
              Text(t.workflow, style: Theme.of(context).textTheme.titleMedium),
              for (var i = 0; i < steps.length; i++)
                ListTile(
                  dense: true,
                  leading: CircleAvatar(radius: 14, child: Text('${i + 1}')),
                  title: Text(steps[i]),
                  trailing: _workflowPhases[i] <= _implementedPhase
                      ? const Icon(Icons.check_circle, color: StatusColors.pass)
                      : NotImplementedChip(phase: _workflowPhases[i]),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
