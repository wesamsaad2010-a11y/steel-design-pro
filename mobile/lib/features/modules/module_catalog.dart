import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';

/// Dashboard entries that map to engine modules. `phase` mirrors
/// steel_engine.modules.MODULES and is used when the engine is unreachable.
class ModuleEntry {
  const ModuleEntry(
    this.key,
    this.icon,
    this.phase,
    this.label, {
    this.route,
    this.projectPath,
  });

  final String key;

  /// Screen for an implemented module that needs no project.
  final String? route;

  /// Screen of an implemented module inside a project, relative to
  /// `/projects/<id>/`; the dashboard asks which project to open.
  final String? projectPath;

  bool get implemented => route != null || projectPath != null;
  final IconData icon;
  final int phase;
  final String Function(AppLocalizations) label;
}

final moduleEntries = <ModuleEntry>[
  ModuleEntry(
    'templates',
    Icons.view_quilt_outlined,
    2,
    (t) => t.structuralTemplates,
    route: '/projects',
  ),
  ModuleEntry(
    'sections',
    Icons.table_chart_outlined,
    2,
    (t) => t.sectionDatabase,
    route: '/sections',
  ),
  ModuleEntry(
    'loads',
    Icons.air,
    3,
    (t) => t.loadCalculator,
    projectPath: 'model/loads',
  ),
  ModuleEntry(
    'analysis',
    Icons.timeline,
    4,
    (t) => t.structuralAnalysis,
    projectPath: 'model/analysis',
  ),
  ModuleEntry(
    'design',
    Icons.straighten,
    5,
    (t) => t.steelDesign,
    projectPath: 'model/design',
  ),
  ModuleEntry(
    'connections',
    Icons.hub_outlined,
    6,
    (t) => t.connectionDesign,
    projectPath: 'connections',
  ),
  ModuleEntry(
    'drawings',
    Icons.architecture,
    7,
    (t) => t.drawings,
    projectPath: 'drawings',
  ),
  ModuleEntry(
    'reports',
    Icons.picture_as_pdf_outlined,
    8,
    (t) => t.reports,
    projectPath: 'reports',
  ),
];

ModuleEntry? moduleByKey(String key) {
  for (final m in moduleEntries) {
    if (m.key == key) return m;
  }
  return null;
}
