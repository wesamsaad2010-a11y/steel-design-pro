import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_ar.dart';
import 'app_localizations_en.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('ar'),
    Locale('en'),
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'Steel Design Pro'**
  String get appTitle;

  /// No description provided for @dashboard.
  ///
  /// In en, this message translates to:
  /// **'Dashboard'**
  String get dashboard;

  /// No description provided for @newProject.
  ///
  /// In en, this message translates to:
  /// **'New Project'**
  String get newProject;

  /// No description provided for @openProject.
  ///
  /// In en, this message translates to:
  /// **'Open Project'**
  String get openProject;

  /// No description provided for @recentProjects.
  ///
  /// In en, this message translates to:
  /// **'Recent Projects'**
  String get recentProjects;

  /// No description provided for @structuralTemplates.
  ///
  /// In en, this message translates to:
  /// **'Structural Templates'**
  String get structuralTemplates;

  /// No description provided for @sectionDatabase.
  ///
  /// In en, this message translates to:
  /// **'Section Database'**
  String get sectionDatabase;

  /// No description provided for @loadCalculator.
  ///
  /// In en, this message translates to:
  /// **'Load Calculator'**
  String get loadCalculator;

  /// No description provided for @structuralAnalysis.
  ///
  /// In en, this message translates to:
  /// **'Structural Analysis'**
  String get structuralAnalysis;

  /// No description provided for @steelDesign.
  ///
  /// In en, this message translates to:
  /// **'Steel Design'**
  String get steelDesign;

  /// No description provided for @connectionDesign.
  ///
  /// In en, this message translates to:
  /// **'Connection Design'**
  String get connectionDesign;

  /// No description provided for @drawings.
  ///
  /// In en, this message translates to:
  /// **'Drawings'**
  String get drawings;

  /// No description provided for @reports.
  ///
  /// In en, this message translates to:
  /// **'Reports'**
  String get reports;

  /// No description provided for @settings.
  ///
  /// In en, this message translates to:
  /// **'Settings'**
  String get settings;

  /// No description provided for @serverOnline.
  ///
  /// In en, this message translates to:
  /// **'Engine online · v{version}'**
  String serverOnline(String version);

  /// No description provided for @serverOffline.
  ///
  /// In en, this message translates to:
  /// **'Engine offline'**
  String get serverOffline;

  /// No description provided for @serverChecking.
  ///
  /// In en, this message translates to:
  /// **'Checking engine…'**
  String get serverChecking;

  /// No description provided for @codesInUse.
  ///
  /// In en, this message translates to:
  /// **'Codes: {codes}'**
  String codesInUse(String codes);

  /// No description provided for @notImplemented.
  ///
  /// In en, this message translates to:
  /// **'Not implemented yet'**
  String get notImplemented;

  /// No description provided for @plannedForPhase.
  ///
  /// In en, this message translates to:
  /// **'Planned for Phase {phase}'**
  String plannedForPhase(int phase);

  /// No description provided for @notImplementedBody.
  ///
  /// In en, this message translates to:
  /// **'This module has no calculations yet. Nothing here produces engineering results until it is implemented and validated.'**
  String get notImplementedBody;

  /// No description provided for @noProjects.
  ///
  /// In en, this message translates to:
  /// **'No projects yet'**
  String get noProjects;

  /// No description provided for @showArchived.
  ///
  /// In en, this message translates to:
  /// **'Show archived'**
  String get showArchived;

  /// No description provided for @projectName.
  ///
  /// In en, this message translates to:
  /// **'Project name'**
  String get projectName;

  /// No description provided for @location.
  ///
  /// In en, this message translates to:
  /// **'Location'**
  String get location;

  /// No description provided for @client.
  ///
  /// In en, this message translates to:
  /// **'Client'**
  String get client;

  /// No description provided for @engineer.
  ///
  /// In en, this message translates to:
  /// **'Engineer'**
  String get engineer;

  /// No description provided for @description.
  ///
  /// In en, this message translates to:
  /// **'Description'**
  String get description;

  /// No description provided for @buildingType.
  ///
  /// In en, this message translates to:
  /// **'Building type'**
  String get buildingType;

  /// No description provided for @riskCategory.
  ///
  /// In en, this message translates to:
  /// **'Risk category (ASCE 7-22 Table 1.5-1)'**
  String get riskCategory;

  /// No description provided for @designMethod.
  ///
  /// In en, this message translates to:
  /// **'Design method'**
  String get designMethod;

  /// No description provided for @unitSystem.
  ///
  /// In en, this message translates to:
  /// **'Unit system'**
  String get unitSystem;

  /// No description provided for @unitsSI.
  ///
  /// In en, this message translates to:
  /// **'Metric (SI)'**
  String get unitsSI;

  /// No description provided for @unitsUS.
  ///
  /// In en, this message translates to:
  /// **'Imperial (US)'**
  String get unitsUS;

  /// No description provided for @designCodes.
  ///
  /// In en, this message translates to:
  /// **'Design codes'**
  String get designCodes;

  /// No description provided for @create.
  ///
  /// In en, this message translates to:
  /// **'Create'**
  String get create;

  /// No description provided for @save.
  ///
  /// In en, this message translates to:
  /// **'Save'**
  String get save;

  /// No description provided for @cancel.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get cancel;

  /// No description provided for @retry.
  ///
  /// In en, this message translates to:
  /// **'Retry'**
  String get retry;

  /// No description provided for @duplicate.
  ///
  /// In en, this message translates to:
  /// **'Duplicate'**
  String get duplicate;

  /// No description provided for @archive.
  ///
  /// In en, this message translates to:
  /// **'Archive'**
  String get archive;

  /// No description provided for @unarchive.
  ///
  /// In en, this message translates to:
  /// **'Restore'**
  String get unarchive;

  /// No description provided for @export.
  ///
  /// In en, this message translates to:
  /// **'Export'**
  String get export;

  /// No description provided for @import.
  ///
  /// In en, this message translates to:
  /// **'Import'**
  String get import;

  /// No description provided for @requiredField.
  ///
  /// In en, this message translates to:
  /// **'Required'**
  String get requiredField;

  /// No description provided for @tooLong.
  ///
  /// In en, this message translates to:
  /// **'Maximum {max} characters'**
  String tooLong(int max);

  /// No description provided for @projectSaved.
  ///
  /// In en, this message translates to:
  /// **'Project saved'**
  String get projectSaved;

  /// No description provided for @projectCreated.
  ///
  /// In en, this message translates to:
  /// **'Project created'**
  String get projectCreated;

  /// No description provided for @projectImported.
  ///
  /// In en, this message translates to:
  /// **'Project imported'**
  String get projectImported;

  /// No description provided for @projectExported.
  ///
  /// In en, this message translates to:
  /// **'Project exported'**
  String get projectExported;

  /// No description provided for @projectDuplicated.
  ///
  /// In en, this message translates to:
  /// **'Project duplicated'**
  String get projectDuplicated;

  /// No description provided for @projectArchived.
  ///
  /// In en, this message translates to:
  /// **'Project archived'**
  String get projectArchived;

  /// No description provided for @projectRestored.
  ///
  /// In en, this message translates to:
  /// **'Project restored'**
  String get projectRestored;

  /// No description provided for @migrated.
  ///
  /// In en, this message translates to:
  /// **'Upgraded from an older file format: {steps}'**
  String migrated(String steps);

  /// No description provided for @conflict.
  ///
  /// In en, this message translates to:
  /// **'This project was changed elsewhere. Reload it before saving.'**
  String get conflict;

  /// No description provided for @offlineCached.
  ///
  /// In en, this message translates to:
  /// **'Engine offline. Showing the last copy saved on this device.'**
  String get offlineCached;

  /// No description provided for @errorPrefix.
  ///
  /// In en, this message translates to:
  /// **'Error: {message}'**
  String errorPrefix(String message);

  /// No description provided for @workflow.
  ///
  /// In en, this message translates to:
  /// **'Workflow'**
  String get workflow;

  /// No description provided for @archived.
  ///
  /// In en, this message translates to:
  /// **'Archived'**
  String get archived;

  /// No description provided for @revision.
  ///
  /// In en, this message translates to:
  /// **'Revision'**
  String get revision;

  /// No description provided for @updated.
  ///
  /// In en, this message translates to:
  /// **'Updated'**
  String get updated;

  /// No description provided for @theme.
  ///
  /// In en, this message translates to:
  /// **'Theme'**
  String get theme;

  /// No description provided for @themeSystem.
  ///
  /// In en, this message translates to:
  /// **'System'**
  String get themeSystem;

  /// No description provided for @themeLight.
  ///
  /// In en, this message translates to:
  /// **'Light'**
  String get themeLight;

  /// No description provided for @themeDark.
  ///
  /// In en, this message translates to:
  /// **'Dark'**
  String get themeDark;

  /// No description provided for @language.
  ///
  /// In en, this message translates to:
  /// **'Language'**
  String get language;

  /// No description provided for @serverUrl.
  ///
  /// In en, this message translates to:
  /// **'Engine server URL'**
  String get serverUrl;

  /// No description provided for @serverUrlHelp.
  ///
  /// In en, this message translates to:
  /// **'Android emulator: http://10.0.2.2:8000 · same PC: http://localhost:8000'**
  String get serverUrlHelp;

  /// No description provided for @defaultUnits.
  ///
  /// In en, this message translates to:
  /// **'Default units for new projects'**
  String get defaultUnits;

  /// No description provided for @about.
  ///
  /// In en, this message translates to:
  /// **'About'**
  String get about;

  /// No description provided for @disclaimer.
  ///
  /// In en, this message translates to:
  /// **'Steel Design Pro is an engineering aid. Results must be reviewed by a qualified engineer. Reports are not sealed or approved by a licensed engineer.'**
  String get disclaimer;

  /// No description provided for @step1.
  ///
  /// In en, this message translates to:
  /// **'Create project'**
  String get step1;

  /// No description provided for @step2.
  ///
  /// In en, this message translates to:
  /// **'Select structural system'**
  String get step2;

  /// No description provided for @step3.
  ///
  /// In en, this message translates to:
  /// **'Define geometry'**
  String get step3;

  /// No description provided for @step4.
  ///
  /// In en, this message translates to:
  /// **'Materials and sections'**
  String get step4;

  /// No description provided for @step5.
  ///
  /// In en, this message translates to:
  /// **'Supports and connections'**
  String get step5;

  /// No description provided for @step6.
  ///
  /// In en, this message translates to:
  /// **'Define loads'**
  String get step6;

  /// No description provided for @step7.
  ///
  /// In en, this message translates to:
  /// **'Load combinations'**
  String get step7;

  /// No description provided for @step8.
  ///
  /// In en, this message translates to:
  /// **'Run analysis'**
  String get step8;

  /// No description provided for @step9.
  ///
  /// In en, this message translates to:
  /// **'Review analysis results'**
  String get step9;

  /// No description provided for @step10.
  ///
  /// In en, this message translates to:
  /// **'Steel design'**
  String get step10;

  /// No description provided for @step11.
  ///
  /// In en, this message translates to:
  /// **'Connection design'**
  String get step11;

  /// No description provided for @step12.
  ///
  /// In en, this message translates to:
  /// **'Generate drawings'**
  String get step12;

  /// No description provided for @step13.
  ///
  /// In en, this message translates to:
  /// **'PDF report'**
  String get step13;

  /// No description provided for @done.
  ///
  /// In en, this message translates to:
  /// **'Done'**
  String get done;

  /// No description provided for @edit.
  ///
  /// In en, this message translates to:
  /// **'Edit'**
  String get edit;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['ar', 'en'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'ar':
      return AppLocalizationsAr();
    case 'en':
      return AppLocalizationsEn();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
