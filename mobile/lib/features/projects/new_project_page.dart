import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/settings.dart';
import '../../core/api_client.dart';
import '../../core/widgets/feedback.dart';
import '../../data/models.dart';
import '../../l10n/app_localizations.dart';
import 'project_form.dart';

class NewProjectPage extends ConsumerStatefulWidget {
  const NewProjectPage({super.key});

  @override
  ConsumerState<NewProjectPage> createState() => _NewProjectPageState();
}

class _NewProjectPageState extends ConsumerState<NewProjectPage> {
  final _formKey = GlobalKey<FormState>();
  late final _values = ProjectFormValues(
    units: ref.read(settingsProvider).defaultUnits,
  );
  bool _busy = false;

  Future<void> _submit() async {
    final t = AppLocalizations.of(context);
    if (!_formKey.currentState!.validate()) return;
    _formKey.currentState!.save();
    setState(() => _busy = true);
    try {
      final env = await ref
          .read(projectRepositoryProvider)
          .create(
            NewProjectRequest(
              name: _values.name,
              location: _values.location,
              client: _values.client,
              engineer: _values.engineer,
              description: _values.description,
              buildingType: _values.buildingType,
              riskCategory: _values.riskCategory,
              method: _values.method,
              units: _values.units,
            ),
          );
      ref.invalidate(projectListProvider);
      if (!mounted) return;
      showMessage(context, t.projectCreated);
      context.go('/projects/${env.document.id}');
    } on ApiException catch (e) {
      if (mounted) showMessage(context, t.errorPrefix(e.message), error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final codes =
        ref.watch(engineHealthProvider).value?.codeSets.join(', ') ??
        'AISC 360-22 + ASCE 7-22';
    return Scaffold(
      appBar: AppBar(title: Text(t.newProject)),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 720),
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              ProjectForm(
                formKey: _formKey,
                values: _values,
                codesLabel: codes,
              ),
              const SizedBox(height: 24),
              FilledButton.icon(
                key: const Key('btn-create'),
                onPressed: _busy ? null : _submit,
                icon: _busy
                    ? const SizedBox.square(
                        dimension: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.check),
                label: Text(t.create),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
