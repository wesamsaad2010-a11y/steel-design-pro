import 'package:material_ui/material_ui.dart';

import '../../data/domain_labels.dart';
import '../../l10n/app_localizations.dart';

/// Editable general-information values of a project.
class ProjectFormValues {
  ProjectFormValues({
    this.name = '',
    this.location = '',
    this.client = '',
    this.engineer = '',
    this.description = '',
    this.buildingType = 'pemb',
    this.riskCategory = 'II',
    this.method = 'LRFD',
    this.units = 'SI',
  });

  String name;
  String location;
  String client;
  String engineer;
  String description;
  String buildingType;
  String riskCategory;
  String method;
  String units;
}

/// Client-side validation mirrors the engine's limits so errors appear while
/// typing. The engine validates again and has the final word.
String? validateText(
  AppLocalizations t,
  String? value, {
  required int max,
  bool required = false,
}) {
  final v = value?.trim() ?? '';
  if (required && v.isEmpty) return t.requiredField;
  if (v.length > max) return t.tooLong(max);
  return null;
}

class ProjectForm extends StatefulWidget {
  const ProjectForm({
    super.key,
    required this.formKey,
    required this.values,
    required this.codesLabel,
    this.enabled = true,
  });

  final GlobalKey<FormState> formKey;
  final ProjectFormValues values;
  final String codesLabel;
  final bool enabled;

  @override
  State<ProjectForm> createState() => _ProjectFormState();
}

class _ProjectFormState extends State<ProjectForm> {
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final lang = Localizations.localeOf(context).languageCode;
    final v = widget.values;
    const gap = SizedBox(height: 12);

    Widget text(
      String label,
      String initial,
      int max,
      void Function(String) onSaved, {
      bool required = false,
      int lines = 1,
      Key? key,
    }) => TextFormField(
      key: key,
      enabled: widget.enabled,
      initialValue: initial,
      maxLines: lines,
      decoration: InputDecoration(labelText: required ? '$label *' : label),
      validator: (s) => validateText(t, s, max: max, required: required),
      onSaved: (s) => onSaved(s?.trim() ?? ''),
    );

    return Form(
      key: widget.formKey,
      autovalidateMode: AutovalidateMode.onUserInteraction,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          text(
            t.projectName,
            v.name,
            200,
            (s) => v.name = s,
            required: true,
            key: const Key('field-name'),
          ),
          gap,
          text(t.location, v.location, 300, (s) => v.location = s),
          gap,
          text(t.client, v.client, 200, (s) => v.client = s),
          gap,
          text(t.engineer, v.engineer, 200, (s) => v.engineer = s),
          gap,
          DropdownButtonFormField<String>(
            initialValue: v.buildingType,
            isExpanded: true,
            decoration: InputDecoration(labelText: t.buildingType),
            items: [
              for (final b in buildingTypes)
                DropdownMenuItem(
                  value: b,
                  child: Text(buildingTypeLabel(b, lang)),
                ),
            ],
            onChanged: widget.enabled
                ? (s) => setState(() => v.buildingType = s!)
                : null,
          ),
          gap,
          DropdownButtonFormField<String>(
            initialValue: v.riskCategory,
            decoration: InputDecoration(labelText: t.riskCategory),
            items: [
              for (final r in riskCategories)
                DropdownMenuItem(value: r, child: Text(r)),
            ],
            onChanged: widget.enabled
                ? (s) => setState(() => v.riskCategory = s!)
                : null,
          ),
          gap,
          InputDecorator(
            decoration: InputDecoration(labelText: t.designCodes),
            child: Text(widget.codesLabel),
          ),
          gap,
          Text(t.designMethod, style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(height: 4),
          SegmentedButton<String>(
            segments: [
              for (final m in designMethods)
                ButtonSegment(value: m, label: Text(m)),
            ],
            selected: {v.method},
            onSelectionChanged: widget.enabled
                ? (s) => setState(() => v.method = s.first)
                : null,
          ),
          gap,
          Text(t.unitSystem, style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(height: 4),
          SegmentedButton<String>(
            segments: [
              ButtonSegment(value: 'SI', label: Text(t.unitsSI)),
              ButtonSegment(value: 'US', label: Text(t.unitsUS)),
            ],
            selected: {v.units},
            onSelectionChanged: widget.enabled
                ? (s) => setState(() => v.units = s.first)
                : null,
          ),
          gap,
          text(
            t.description,
            v.description,
            2000,
            (s) => v.description = s,
            lines: 3,
          ),
        ],
      ),
    );
  }
}
