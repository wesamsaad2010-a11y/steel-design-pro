// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appTitle => 'Steel Design Pro';

  @override
  String get dashboard => 'Dashboard';

  @override
  String get newProject => 'New Project';

  @override
  String get openProject => 'Open Project';

  @override
  String get recentProjects => 'Recent Projects';

  @override
  String get structuralTemplates => 'Structural Templates';

  @override
  String get sectionDatabase => 'Section Database';

  @override
  String get loadCalculator => 'Load Calculator';

  @override
  String get structuralAnalysis => 'Structural Analysis';

  @override
  String get steelDesign => 'Steel Design';

  @override
  String get connectionDesign => 'Connection Design';

  @override
  String get drawings => 'Drawings';

  @override
  String get reports => 'Reports';

  @override
  String get settings => 'Settings';

  @override
  String serverOnline(String version) {
    return 'Engine online · v$version';
  }

  @override
  String get serverOffline => 'Engine offline';

  @override
  String get serverChecking => 'Checking engine…';

  @override
  String codesInUse(String codes) {
    return 'Codes: $codes';
  }

  @override
  String get notImplemented => 'Not implemented yet';

  @override
  String plannedForPhase(int phase) {
    return 'Planned for Phase $phase';
  }

  @override
  String get notImplementedBody =>
      'This module has no calculations yet. Nothing here produces engineering results until it is implemented and validated.';

  @override
  String get noProjects => 'No projects yet';

  @override
  String get showArchived => 'Show archived';

  @override
  String get projectName => 'Project name';

  @override
  String get location => 'Location';

  @override
  String get client => 'Client';

  @override
  String get engineer => 'Engineer';

  @override
  String get description => 'Description';

  @override
  String get buildingType => 'Building type';

  @override
  String get riskCategory => 'Risk category (ASCE 7-22 Table 1.5-1)';

  @override
  String get designMethod => 'Design method';

  @override
  String get unitSystem => 'Unit system';

  @override
  String get unitsSI => 'Metric (SI)';

  @override
  String get unitsUS => 'Imperial (US)';

  @override
  String get designCodes => 'Design codes';

  @override
  String get create => 'Create';

  @override
  String get save => 'Save';

  @override
  String get cancel => 'Cancel';

  @override
  String get retry => 'Retry';

  @override
  String get duplicate => 'Duplicate';

  @override
  String get archive => 'Archive';

  @override
  String get unarchive => 'Restore';

  @override
  String get export => 'Export';

  @override
  String get import => 'Import';

  @override
  String get requiredField => 'Required';

  @override
  String tooLong(int max) {
    return 'Maximum $max characters';
  }

  @override
  String get projectSaved => 'Project saved';

  @override
  String get projectCreated => 'Project created';

  @override
  String get projectImported => 'Project imported';

  @override
  String get projectExported => 'Project exported';

  @override
  String get projectDuplicated => 'Project duplicated';

  @override
  String get projectArchived => 'Project archived';

  @override
  String get projectRestored => 'Project restored';

  @override
  String migrated(String steps) {
    return 'Upgraded from an older file format: $steps';
  }

  @override
  String get conflict =>
      'This project was changed elsewhere. Reload it before saving.';

  @override
  String get offlineCached =>
      'Engine offline. Showing the last copy saved on this device.';

  @override
  String errorPrefix(String message) {
    return 'Error: $message';
  }

  @override
  String get workflow => 'Workflow';

  @override
  String get archived => 'Archived';

  @override
  String get revision => 'Revision';

  @override
  String get updated => 'Updated';

  @override
  String get theme => 'Theme';

  @override
  String get themeSystem => 'System';

  @override
  String get themeLight => 'Light';

  @override
  String get themeDark => 'Dark';

  @override
  String get language => 'Language';

  @override
  String get serverUrl => 'Engine server URL';

  @override
  String get serverUrlHelp =>
      'Android emulator: http://10.0.2.2:8000 · same PC: http://localhost:8000';

  @override
  String get defaultUnits => 'Default units for new projects';

  @override
  String get about => 'About';

  @override
  String get disclaimer =>
      'Steel Design Pro is an engineering aid. Results must be reviewed by a qualified engineer. Reports are not sealed or approved by a licensed engineer.';

  @override
  String get step1 => 'Create project';

  @override
  String get step2 => 'Select structural system';

  @override
  String get step3 => 'Define geometry';

  @override
  String get step4 => 'Materials and sections';

  @override
  String get step5 => 'Supports and connections';

  @override
  String get step6 => 'Define loads';

  @override
  String get step7 => 'Load combinations';

  @override
  String get step8 => 'Run analysis';

  @override
  String get step9 => 'Review analysis results';

  @override
  String get step10 => 'Steel design';

  @override
  String get step11 => 'Connection design';

  @override
  String get step12 => 'Generate drawings';

  @override
  String get step13 => 'PDF report';

  @override
  String get done => 'Done';

  @override
  String get edit => 'Edit';
}
