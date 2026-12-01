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

/// Assigns a section and a material to all members of each role.
class AssignPage extends ConsumerWidget {
  const AssignPage({super.key, required this.projectId});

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
      data: (loaded) => _AssignView(
        key: ValueKey(loaded.value.version),
        envelope: loaded.value,
        readOnly: loaded.fromCache,
      ),
    );
  }
}

class _AssignView extends ConsumerStatefulWidget {
  const _AssignView({
    super.key,
    required this.envelope,
    required this.readOnly,
  });

  final ProjectEnvelope envelope;
  final bool readOnly;

  @override
  ConsumerState<_AssignView> createState() => _AssignViewState();
}

class _AssignViewState extends ConsumerState<_AssignView> {
  late Map<String, dynamic> _model = widget.envelope.document.model.json;
  bool _dirty = false;
  bool _busy = false;

  String get _units => widget.envelope.document.units;

  Future<void> _chooseSection(String role) async {
    final def = await context.push<Map<String, dynamic>>(
      '/sections/pick?units=$_units',
    );
    if (def == null || !mounted) return;
    setState(() {
      _model = assignRole(_model, role, section: def);
      _dirty = true;
    });
  }

  void _setMaterial(String role, String id) => setState(() {
    _model = assignRole(_model, role, materialId: id);
    _dirty = true;
  });

  Future<void> _save() async {
    final t = AppLocalizations.of(context);
    final env = widget.envelope;
    setState(() => _busy = true);
    try {
      await ref
          .read(projectRepositoryProvider)
          .save(env.document.withModel(_model), expectedVersion: env.version);
      ref.invalidate(projectProvider(env.document.id));
      if (mounted) {
        showMessage(context, t.assignmentsSaved);
        context.go('/projects/${env.document.id}/model');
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

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final model = StructuralModel(_model);
    final materials = ref.watch(materialsProvider);
    return Scaffold(
      appBar: AppBar(title: Text(t.sectionsAndMaterials)),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 820),
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text(t.assignHelp, style: Theme.of(context).textTheme.bodySmall),
              const SizedBox(height: 12),
              for (final e in model.roleCounts.entries)
                _RoleCard(
                  role: e.key,
                  count: e.value,
                  model: model,
                  materials: materials.value ?? const [],
                  units: _units,
                  enabled: !widget.readOnly,
                  onChooseSection: () => _chooseSection(e.key),
                  onMaterial: (id) => _setMaterial(e.key, id),
                ),
              if (materials.hasError)
                Text(t.errorPrefix(materials.error.toString())),
              const SizedBox(height: 16),
              FilledButton.icon(
                key: const Key('btn-save-assign'),
                onPressed: _dirty && !_busy && !widget.readOnly ? _save : null,
                icon: const Icon(Icons.save),
                label: Text(t.save),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RoleCard extends StatelessWidget {
  const _RoleCard({
    required this.role,
    required this.count,
    required this.model,
    required this.materials,
    required this.units,
    required this.enabled,
    required this.onChooseSection,
    required this.onMaterial,
  });

  final String role;
  final int count;
  final StructuralModel model;
  final List<MaterialInfo> materials;
  final String units;
  final bool enabled;
  final VoidCallback onChooseSection;
  final ValueChanged<String> onMaterial;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final (sectionId, materialId) = roleAssignment(model, role);
    final members = model.members.where((m) => m.role == role);
    final mixedSection =
        sectionId == null && members.any((m) => m.section != null);
    final section = model.sectionById(sectionId);
    final sectionText = section != null
        ? sectionLabel(section)
        : mixedSection
        ? t.mixed
        : t.notAssigned;
    final knownMaterial = materials.any((m) => m.id == materialId);
    return Card(
      key: Key('role-$role'),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '${roleLabel(t, role)} · ${t.memberCount(count)}',
              style: Theme.of(context).textTheme.titleSmall,
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: Text(
                    '${t.section}: $sectionText',
                    key: Key('section-of-$role'),
                  ),
                ),
                OutlinedButton(
                  key: Key('btn-section-$role'),
                  onPressed: enabled ? onChooseSection : null,
                  child: Text(t.choose),
                ),
              ],
            ),
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              key: Key('material-$role'),
              initialValue: knownMaterial ? materialId : null,
              isExpanded: true,
              decoration: InputDecoration(labelText: t.material, isDense: true),
              items: [
                for (final m in materials)
                  DropdownMenuItem(
                    value: m.id,
                    child: Text(
                      '${m.name} · Fy ${formatNumber(toDisplayStress(m.fy, units))} ${stressUnit(units)}',
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
              ],
              onChanged: enabled
                  ? (v) => v == null ? null : onMaterial(v)
                  : null,
            ),
          ],
        ),
      ),
    );
  }
}
