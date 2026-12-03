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

  /// No description provided for @andMore.
  ///
  /// In en, this message translates to:
  /// **'…and {count} more'**
  String andMore(int count);

  /// No description provided for @assignHelp.
  ///
  /// In en, this message translates to:
  /// **'Choose a section and a material for each member type. All members of that type get the same assignment. Sections are checked by the engine when you save.'**
  String get assignHelp;

  /// No description provided for @assignmentsSaved.
  ///
  /// In en, this message translates to:
  /// **'Sections and materials saved'**
  String get assignmentsSaved;

  /// No description provided for @baseFixed.
  ///
  /// In en, this message translates to:
  /// **'Fixed'**
  String get baseFixed;

  /// No description provided for @basePinned.
  ///
  /// In en, this message translates to:
  /// **'Pinned'**
  String get basePinned;

  /// No description provided for @calculateProperties.
  ///
  /// In en, this message translates to:
  /// **'Calculate properties'**
  String get calculateProperties;

  /// No description provided for @choose.
  ///
  /// In en, this message translates to:
  /// **'Choose'**
  String get choose;

  /// No description provided for @chooseSection.
  ///
  /// In en, this message translates to:
  /// **'Choose a section'**
  String get chooseSection;

  /// No description provided for @coldFormedNote.
  ///
  /// In en, this message translates to:
  /// **'Out-to-out dimensions with base-metal thickness t and inside bend radius R. Gross-section properties only; effective widths (AISI S100) are part of member design in Phase 5.'**
  String get coldFormedNote;

  /// No description provided for @dashedUnassigned.
  ///
  /// In en, this message translates to:
  /// **'Dashed: no section yet'**
  String get dashedUnassigned;

  /// No description provided for @dimBottomFlangeThickness.
  ///
  /// In en, this message translates to:
  /// **'Bottom flange thickness'**
  String get dimBottomFlangeThickness;

  /// No description provided for @dimBottomFlangeWidth.
  ///
  /// In en, this message translates to:
  /// **'Bottom flange width'**
  String get dimBottomFlangeWidth;

  /// No description provided for @dimDepth.
  ///
  /// In en, this message translates to:
  /// **'Depth'**
  String get dimDepth;

  /// No description provided for @dimFlangeWidth.
  ///
  /// In en, this message translates to:
  /// **'Flange width'**
  String get dimFlangeWidth;

  /// No description provided for @dimInsideRadius.
  ///
  /// In en, this message translates to:
  /// **'Inside bend radius R'**
  String get dimInsideRadius;

  /// No description provided for @dimLip.
  ///
  /// In en, this message translates to:
  /// **'Lip'**
  String get dimLip;

  /// No description provided for @dimThickness.
  ///
  /// In en, this message translates to:
  /// **'Thickness t'**
  String get dimThickness;

  /// No description provided for @dimTopFlangeThickness.
  ///
  /// In en, this message translates to:
  /// **'Top flange thickness'**
  String get dimTopFlangeThickness;

  /// No description provided for @dimTopFlangeWidth.
  ///
  /// In en, this message translates to:
  /// **'Top flange width'**
  String get dimTopFlangeWidth;

  /// No description provided for @dimWebThickness.
  ///
  /// In en, this message translates to:
  /// **'Web thickness'**
  String get dimWebThickness;

  /// No description provided for @elementFrame.
  ///
  /// In en, this message translates to:
  /// **'Frame element'**
  String get elementFrame;

  /// No description provided for @elementTruss.
  ///
  /// In en, this message translates to:
  /// **'Truss element (axial only)'**
  String get elementTruss;

  /// No description provided for @fieldBase.
  ///
  /// In en, this message translates to:
  /// **'Column bases'**
  String get fieldBase;

  /// No description provided for @fieldBays.
  ///
  /// In en, this message translates to:
  /// **'Number of bays'**
  String get fieldBays;

  /// No description provided for @fieldBracingBays.
  ///
  /// In en, this message translates to:
  /// **'Braced bays'**
  String get fieldBracingBays;

  /// No description provided for @fieldCantileverLeft.
  ///
  /// In en, this message translates to:
  /// **'Cantilever left'**
  String get fieldCantileverLeft;

  /// No description provided for @fieldCantileverRight.
  ///
  /// In en, this message translates to:
  /// **'Cantilever right'**
  String get fieldCantileverRight;

  /// No description provided for @fieldColumnHeight.
  ///
  /// In en, this message translates to:
  /// **'Column height'**
  String get fieldColumnHeight;

  /// No description provided for @fieldDepth.
  ///
  /// In en, this message translates to:
  /// **'Truss depth'**
  String get fieldDepth;

  /// No description provided for @fieldEaveHeight.
  ///
  /// In en, this message translates to:
  /// **'Eave height'**
  String get fieldEaveHeight;

  /// No description provided for @fieldLength.
  ///
  /// In en, this message translates to:
  /// **'Building length'**
  String get fieldLength;

  /// No description provided for @fieldPanels.
  ///
  /// In en, this message translates to:
  /// **'Number of panels'**
  String get fieldPanels;

  /// No description provided for @fieldPattern.
  ///
  /// In en, this message translates to:
  /// **'Truss type'**
  String get fieldPattern;

  /// No description provided for @fieldRidgeHeight.
  ///
  /// In en, this message translates to:
  /// **'Ridge height'**
  String get fieldRidgeHeight;

  /// No description provided for @fieldRoof.
  ///
  /// In en, this message translates to:
  /// **'Roof shape'**
  String get fieldRoof;

  /// No description provided for @fieldSingleFrame.
  ///
  /// In en, this message translates to:
  /// **'One 2D frame only'**
  String get fieldSingleFrame;

  /// No description provided for @fieldSlope.
  ///
  /// In en, this message translates to:
  /// **'Roof slope'**
  String get fieldSlope;

  /// No description provided for @fieldSpan.
  ///
  /// In en, this message translates to:
  /// **'Span'**
  String get fieldSpan;

  /// No description provided for @fieldSpans.
  ///
  /// In en, this message translates to:
  /// **'Spans across the width'**
  String get fieldSpans;

  /// No description provided for @fieldWidth.
  ///
  /// In en, this message translates to:
  /// **'Building width'**
  String get fieldWidth;

  /// No description provided for @generateGeometry.
  ///
  /// In en, this message translates to:
  /// **'Generate geometry'**
  String get generateGeometry;

  /// No description provided for @generatePreview.
  ///
  /// In en, this message translates to:
  /// **'Generate preview'**
  String get generatePreview;

  /// No description provided for @geometrySaved.
  ///
  /// In en, this message translates to:
  /// **'Geometry saved to the project'**
  String get geometrySaved;

  /// No description provided for @geometryWizard.
  ///
  /// In en, this message translates to:
  /// **'Geometry templates'**
  String get geometryWizard;

  /// No description provided for @helpBracingBays.
  ///
  /// In en, this message translates to:
  /// **'Bay numbers with roof and wall X-bracing, e.g. 1, 8'**
  String get helpBracingBays;

  /// No description provided for @helpRidgeHeight.
  ///
  /// In en, this message translates to:
  /// **'For a mono-slope roof: the high eave'**
  String get helpRidgeHeight;

  /// No description provided for @helpSlope.
  ///
  /// In en, this message translates to:
  /// **'Rise per run toward +X, e.g. 5 = 5 %'**
  String get helpSlope;

  /// No description provided for @helpSpans.
  ///
  /// In en, this message translates to:
  /// **'Leave empty for one span, or list widths, e.g. 12, 12'**
  String get helpSpans;

  /// No description provided for @invalidList.
  ///
  /// In en, this message translates to:
  /// **'Check the list in “{field}”'**
  String invalidList(String field);

  /// No description provided for @invalidNumber.
  ///
  /// In en, this message translates to:
  /// **'Enter a number'**
  String get invalidNumber;

  /// No description provided for @issueCount.
  ///
  /// In en, this message translates to:
  /// **'{code} · {count}'**
  String issueCount(String code, int count);

  /// No description provided for @lengthLabel.
  ///
  /// In en, this message translates to:
  /// **'Length'**
  String get lengthLabel;

  /// No description provided for @material.
  ///
  /// In en, this message translates to:
  /// **'Material'**
  String get material;

  /// No description provided for @member.
  ///
  /// In en, this message translates to:
  /// **'Member'**
  String get member;

  /// No description provided for @memberCount.
  ///
  /// In en, this message translates to:
  /// **'{count} members'**
  String memberCount(int count);

  /// No description provided for @mixed.
  ///
  /// In en, this message translates to:
  /// **'Mixed'**
  String get mixed;

  /// No description provided for @modelCheck.
  ///
  /// In en, this message translates to:
  /// **'Model check'**
  String get modelCheck;

  /// No description provided for @modelCheckOffline.
  ///
  /// In en, this message translates to:
  /// **'The model check needs the engine server.'**
  String get modelCheckOffline;

  /// No description provided for @modelCheckPassed.
  ///
  /// In en, this message translates to:
  /// **'No problems found in the model'**
  String get modelCheckPassed;

  /// No description provided for @modelCheckSummary.
  ///
  /// In en, this message translates to:
  /// **'{errors} errors · {warnings} warnings'**
  String modelCheckSummary(int errors, int warnings);

  /// No description provided for @modelCounts.
  ///
  /// In en, this message translates to:
  /// **'{nodes} nodes · {members} members · {supports} supports'**
  String modelCounts(int nodes, int members, int supports);

  /// No description provided for @mustBePositive.
  ///
  /// In en, this message translates to:
  /// **'Must be greater than zero'**
  String get mustBePositive;

  /// No description provided for @noGeometry.
  ///
  /// In en, this message translates to:
  /// **'No geometry yet'**
  String get noGeometry;

  /// No description provided for @noGeometryHelp.
  ///
  /// In en, this message translates to:
  /// **'Generate a frame building, canopy or truss from a template.'**
  String get noGeometryHelp;

  /// No description provided for @noSectionSources.
  ///
  /// In en, this message translates to:
  /// **'No section sources are available on the engine server.'**
  String get noSectionSources;

  /// No description provided for @noSectionsFound.
  ///
  /// In en, this message translates to:
  /// **'No sections found'**
  String get noSectionsFound;

  /// No description provided for @nodes.
  ///
  /// In en, this message translates to:
  /// **'Nodes'**
  String get nodes;

  /// No description provided for @notAssigned.
  ///
  /// In en, this message translates to:
  /// **'Not assigned'**
  String get notAssigned;

  /// No description provided for @notImported.
  ///
  /// In en, this message translates to:
  /// **'not imported'**
  String get notImported;

  /// No description provided for @notValidated.
  ///
  /// In en, this message translates to:
  /// **'NOT VALIDATED'**
  String get notValidated;

  /// No description provided for @plane2d.
  ///
  /// In en, this message translates to:
  /// **'2D frame (XZ)'**
  String get plane2d;

  /// No description provided for @plane3d.
  ///
  /// In en, this message translates to:
  /// **'3D model'**
  String get plane3d;

  /// No description provided for @preview.
  ///
  /// In en, this message translates to:
  /// **'Preview'**
  String get preview;

  /// No description provided for @regenerateGeometry.
  ///
  /// In en, this message translates to:
  /// **'Change geometry'**
  String get regenerateGeometry;

  /// No description provided for @replace.
  ///
  /// In en, this message translates to:
  /// **'Replace'**
  String get replace;

  /// No description provided for @replaceGeometryBody.
  ///
  /// In en, this message translates to:
  /// **'The project already has {count} members. Saving replaces its nodes, members and supports, including their section assignments. Section definitions are kept.'**
  String replaceGeometryBody(int count);

  /// No description provided for @replaceGeometryTitle.
  ///
  /// In en, this message translates to:
  /// **'Replace the existing geometry?'**
  String get replaceGeometryTitle;

  /// No description provided for @resetView.
  ///
  /// In en, this message translates to:
  /// **'Reset view'**
  String get resetView;

  /// No description provided for @roleBeam.
  ///
  /// In en, this message translates to:
  /// **'Beams'**
  String get roleBeam;

  /// No description provided for @roleBrace.
  ///
  /// In en, this message translates to:
  /// **'Bracing'**
  String get roleBrace;

  /// No description provided for @roleColumn.
  ///
  /// In en, this message translates to:
  /// **'Columns'**
  String get roleColumn;

  /// No description provided for @roleEaveStrut.
  ///
  /// In en, this message translates to:
  /// **'Eave struts'**
  String get roleEaveStrut;

  /// No description provided for @roleOther.
  ///
  /// In en, this message translates to:
  /// **'Other'**
  String get roleOther;

  /// No description provided for @roleRafter.
  ///
  /// In en, this message translates to:
  /// **'Rafters'**
  String get roleRafter;

  /// No description provided for @roleStrut.
  ///
  /// In en, this message translates to:
  /// **'Struts'**
  String get roleStrut;

  /// No description provided for @roleTrussChord.
  ///
  /// In en, this message translates to:
  /// **'Truss chords'**
  String get roleTrussChord;

  /// No description provided for @roleTrussWeb.
  ///
  /// In en, this message translates to:
  /// **'Truss web members'**
  String get roleTrussWeb;

  /// No description provided for @roofFlat.
  ///
  /// In en, this message translates to:
  /// **'Flat'**
  String get roofFlat;

  /// No description provided for @roofGable.
  ///
  /// In en, this message translates to:
  /// **'Gable (two slopes)'**
  String get roofGable;

  /// No description provided for @roofMonoSlope.
  ///
  /// In en, this message translates to:
  /// **'Mono-slope'**
  String get roofMonoSlope;

  /// No description provided for @saveToProject.
  ///
  /// In en, this message translates to:
  /// **'Save to project'**
  String get saveToProject;

  /// No description provided for @searchSections.
  ///
  /// In en, this message translates to:
  /// **'Search, e.g. W18 or IPE 300'**
  String get searchSections;

  /// No description provided for @section.
  ///
  /// In en, this message translates to:
  /// **'Section'**
  String get section;

  /// No description provided for @sectionFamily.
  ///
  /// In en, this message translates to:
  /// **'Section type'**
  String get sectionFamily;

  /// No description provided for @sectionsAndMaterials.
  ///
  /// In en, this message translates to:
  /// **'Sections and materials'**
  String get sectionsAndMaterials;

  /// No description provided for @sourceLabel.
  ///
  /// In en, this message translates to:
  /// **'Source'**
  String get sourceLabel;

  /// No description provided for @structuralModel.
  ///
  /// In en, this message translates to:
  /// **'Structural model'**
  String get structuralModel;

  /// No description provided for @sumFrameSpacing.
  ///
  /// In en, this message translates to:
  /// **'Frame spacing'**
  String get sumFrameSpacing;

  /// No description provided for @sumFrames.
  ///
  /// In en, this message translates to:
  /// **'Frames'**
  String get sumFrames;

  /// No description provided for @sumPanelLength.
  ///
  /// In en, this message translates to:
  /// **'Panel length'**
  String get sumPanelLength;

  /// No description provided for @sumRoofSlope.
  ///
  /// In en, this message translates to:
  /// **'Roof slope'**
  String get sumRoofSlope;

  /// No description provided for @sumRoofSlopeLeft.
  ///
  /// In en, this message translates to:
  /// **'Left roof slope'**
  String get sumRoofSlopeLeft;

  /// No description provided for @sumRoofSlopeRight.
  ///
  /// In en, this message translates to:
  /// **'Right roof slope'**
  String get sumRoofSlopeRight;

  /// No description provided for @sumSpans.
  ///
  /// In en, this message translates to:
  /// **'Spans'**
  String get sumSpans;

  /// No description provided for @templateCanopy.
  ///
  /// In en, this message translates to:
  /// **'Canopy'**
  String get templateCanopy;

  /// No description provided for @templateFrameBuilding.
  ///
  /// In en, this message translates to:
  /// **'Frame building'**
  String get templateFrameBuilding;

  /// No description provided for @templateNote.
  ///
  /// In en, this message translates to:
  /// **'Templates create nodes, members and supports only. Sections, loads and analysis come next; nothing here is a design result.'**
  String get templateNote;

  /// No description provided for @templateTruss.
  ///
  /// In en, this message translates to:
  /// **'Truss'**
  String get templateTruss;

  /// No description provided for @useSection.
  ///
  /// In en, this message translates to:
  /// **'Use this section'**
  String get useSection;

  /// No description provided for @view3d.
  ///
  /// In en, this message translates to:
  /// **'3D view'**
  String get view3d;

  /// No description provided for @viewFront.
  ///
  /// In en, this message translates to:
  /// **'Front view (XZ)'**
  String get viewFront;

  /// No description provided for @viewHint2d.
  ///
  /// In en, this message translates to:
  /// **'Drag to pan · pinch or scroll to zoom · tap a member'**
  String get viewHint2d;

  /// No description provided for @viewHint3d.
  ///
  /// In en, this message translates to:
  /// **'Drag to rotate · two fingers to pan · pinch or scroll to zoom · tap a member'**
  String get viewHint3d;

  /// No description provided for @viewPlan.
  ///
  /// In en, this message translates to:
  /// **'Plan view (XY)'**
  String get viewPlan;

  /// No description provided for @viewSide.
  ///
  /// In en, this message translates to:
  /// **'Side view (YZ)'**
  String get viewSide;

  /// No description provided for @addAreaLoad.
  ///
  /// In en, this message translates to:
  /// **'Dead / live area load'**
  String get addAreaLoad;

  /// No description provided for @addRoofLive.
  ///
  /// In en, this message translates to:
  /// **'Roof live load'**
  String get addRoofLive;

  /// No description provided for @addSeismic.
  ///
  /// In en, this message translates to:
  /// **'Seismic (ELF)'**
  String get addSeismic;

  /// No description provided for @applyReduction.
  ///
  /// In en, this message translates to:
  /// **'Apply the reduction of Section 4.8 (R1, R2)'**
  String get applyReduction;

  /// No description provided for @areaLoad.
  ///
  /// In en, this message translates to:
  /// **'Area load'**
  String get areaLoad;

  /// No description provided for @areaLoadHelp.
  ///
  /// In en, this message translates to:
  /// **'Downward load on the roof, e.g. sheeting and purlins, or collateral'**
  String get areaLoadHelp;

  /// No description provided for @combinationsHelp.
  ///
  /// In en, this message translates to:
  /// **'Combinations follow ASCE 7-22 Sections 2.3 (LRFD) or 2.4 (ASD), for the project\'s design method. Snow and rain loads are deferred.'**
  String get combinationsHelp;

  /// No description provided for @combinationsSaved.
  ///
  /// In en, this message translates to:
  /// **'{count} combinations saved'**
  String combinationsSaved(int count);

  /// No description provided for @combinationsTitle.
  ///
  /// In en, this message translates to:
  /// **'Load combinations ({method})'**
  String combinationsTitle(String method);

  /// No description provided for @delete.
  ///
  /// In en, this message translates to:
  /// **'Delete'**
  String get delete;

  /// No description provided for @deleteLoadCaseBody.
  ///
  /// In en, this message translates to:
  /// **'Its loads are removed, and the load combinations must be generated again.'**
  String get deleteLoadCaseBody;

  /// No description provided for @deleteLoadCaseTitle.
  ///
  /// In en, this message translates to:
  /// **'Delete load case {id}?'**
  String deleteLoadCaseTitle(String id);

  /// No description provided for @generateCombinations.
  ///
  /// In en, this message translates to:
  /// **'Generate combinations'**
  String get generateCombinations;

  /// No description provided for @includeSelfWeight.
  ///
  /// In en, this message translates to:
  /// **'Include member self-weight'**
  String get includeSelfWeight;

  /// No description provided for @invalidCaseId.
  ///
  /// In en, this message translates to:
  /// **'Use 1-20 letters, digits or _ . + -'**
  String get invalidCaseId;

  /// No description provided for @liveFactorReduced.
  ///
  /// In en, this message translates to:
  /// **'Use 0.5L in combinations 3a, 4a and 6'**
  String get liveFactorReduced;

  /// No description provided for @liveFactorReducedHelp.
  ///
  /// In en, this message translates to:
  /// **'ASCE 7-22 2.3.1 Exception 1: only where Lo ≤ 100 psf, not for garages or public assembly'**
  String get liveFactorReducedHelp;

  /// No description provided for @loadCaseDeleted.
  ///
  /// In en, this message translates to:
  /// **'Load case deleted'**
  String get loadCaseDeleted;

  /// No description provided for @loadCaseId.
  ///
  /// In en, this message translates to:
  /// **'Load case name (ID)'**
  String get loadCaseId;

  /// No description provided for @loadCaseName.
  ///
  /// In en, this message translates to:
  /// **'Description'**
  String get loadCaseName;

  /// No description provided for @loadCaseNameHelp.
  ///
  /// In en, this message translates to:
  /// **'e.g. Sheeting and purlins, Collateral'**
  String get loadCaseNameHelp;

  /// No description provided for @loadCaseSaved.
  ///
  /// In en, this message translates to:
  /// **'Load case saved'**
  String get loadCaseSaved;

  /// No description provided for @loadCases.
  ///
  /// In en, this message translates to:
  /// **'Load cases'**
  String get loadCases;

  /// No description provided for @loadCounts.
  ///
  /// In en, this message translates to:
  /// **'{members} member loads · {nodes} nodal loads'**
  String loadCounts(int members, int nodes);

  /// No description provided for @loadDiagram.
  ///
  /// In en, this message translates to:
  /// **'Loads of case {id}'**
  String loadDiagram(String id);

  /// No description provided for @loadType.
  ///
  /// In en, this message translates to:
  /// **'Load type (ASCE 7-22 2.2)'**
  String get loadType;

  /// No description provided for @loads.
  ///
  /// In en, this message translates to:
  /// **'Loads'**
  String get loads;

  /// No description provided for @loadsCount.
  ///
  /// In en, this message translates to:
  /// **'Loads ({count})'**
  String loadsCount(int count);

  /// No description provided for @loadsIntro.
  ///
  /// In en, this message translates to:
  /// **'Each generator creates load cases from your inputs and records the inputs and code equations used. Values marked NOT VALIDATED still need checking against the standard. Tap the eye to draw a case on the model.'**
  String get loadsIntro;

  /// No description provided for @loadsNeedGeometry.
  ///
  /// In en, this message translates to:
  /// **'Generate the geometry first.'**
  String get loadsNeedGeometry;

  /// No description provided for @noCombinations.
  ///
  /// In en, this message translates to:
  /// **'No combinations yet'**
  String get noCombinations;

  /// No description provided for @noLoadCases.
  ///
  /// In en, this message translates to:
  /// **'No load cases yet'**
  String get noLoadCases;

  /// No description provided for @perHorizontalArea.
  ///
  /// In en, this message translates to:
  /// **'Per horizontal (plan) area'**
  String get perHorizontalArea;

  /// No description provided for @perHorizontalAreaHelp.
  ///
  /// In en, this message translates to:
  /// **'Off: per sloped roof area (dead loads). On: per plan area (live, rain).'**
  String get perHorizontalAreaHelp;

  /// No description provided for @periodEbf.
  ///
  /// In en, this message translates to:
  /// **'Steel eccentrically or buckling-restrained braced frame'**
  String get periodEbf;

  /// No description provided for @periodMomentFrame.
  ///
  /// In en, this message translates to:
  /// **'Steel moment-resisting frame'**
  String get periodMomentFrame;

  /// No description provided for @periodOther.
  ///
  /// In en, this message translates to:
  /// **'All other systems (e.g. concentric bracing)'**
  String get periodOther;

  /// No description provided for @periodType.
  ///
  /// In en, this message translates to:
  /// **'Structure type for Ta (Table 12.8-2)'**
  String get periodType;

  /// No description provided for @redundancyFactor.
  ///
  /// In en, this message translates to:
  /// **'Redundancy factor ρ (Section 12.3.4)'**
  String get redundancyFactor;

  /// No description provided for @replaceLoadCaseBody.
  ///
  /// In en, this message translates to:
  /// **'The existing loads of this case are replaced, and the combinations must be generated again.'**
  String get replaceLoadCaseBody;

  /// No description provided for @replaceLoadCaseTitle.
  ///
  /// In en, this message translates to:
  /// **'Replace load case {id}?'**
  String replaceLoadCaseTitle(String id);

  /// No description provided for @responseFactor.
  ///
  /// In en, this message translates to:
  /// **'Response modification coefficient R'**
  String get responseFactor;

  /// No description provided for @responseFactorHelp.
  ///
  /// In en, this message translates to:
  /// **'From Table 12.2-1 for your seismic force-resisting system (e.g. 3.5 for steel ordinary moment frames; check the height limits)'**
  String get responseFactorHelp;

  /// No description provided for @riskCategoryUsed.
  ///
  /// In en, this message translates to:
  /// **'Importance factor Ie from the project\'s risk category {cat} (Table 1.5-2)'**
  String riskCategoryUsed(String cat);

  /// No description provided for @roofLiveHelp.
  ///
  /// In en, this message translates to:
  /// **'Lo = 20 psf (0.96 kPa), ordinary flat, pitched or curved roofs (Table 4.3-1), applied per plan area.'**
  String get roofLiveHelp;

  /// No description provided for @seismicHelp.
  ///
  /// In en, this message translates to:
  /// **'Enter SDS, SD1, S1 and TL for the site from the ASCE Hazard Tool or your local code. The software never assumes them. The period uses Ta and Cu (no analysis yet).'**
  String get seismicHelp;

  /// No description provided for @seismicWeight.
  ///
  /// In en, this message translates to:
  /// **'Effective seismic weight W'**
  String get seismicWeight;

  /// No description provided for @showOnModel.
  ///
  /// In en, this message translates to:
  /// **'Show on the model'**
  String get showOnModel;

  /// No description provided for @tributaryWidth.
  ///
  /// In en, this message translates to:
  /// **'Tributary width'**
  String get tributaryWidth;

  /// No description provided for @tributaryWidthHelp.
  ///
  /// In en, this message translates to:
  /// **'Single frame: the spacing to the neighbouring frames'**
  String get tributaryWidthHelp;

  /// No description provided for @typeDead.
  ///
  /// In en, this message translates to:
  /// **'Dead (D)'**
  String get typeDead;

  /// No description provided for @typeLive.
  ///
  /// In en, this message translates to:
  /// **'Live (L)'**
  String get typeLive;

  /// No description provided for @typeRain.
  ///
  /// In en, this message translates to:
  /// **'Rain (R)'**
  String get typeRain;

  /// No description provided for @typeRoofLive.
  ///
  /// In en, this message translates to:
  /// **'Roof live (Lr)'**
  String get typeRoofLive;

  /// No description provided for @typeSeismic.
  ///
  /// In en, this message translates to:
  /// **'Seismic (E)'**
  String get typeSeismic;

  /// No description provided for @typeSnow.
  ///
  /// In en, this message translates to:
  /// **'Snow (S)'**
  String get typeSnow;

  /// No description provided for @typeWind.
  ///
  /// In en, this message translates to:
  /// **'Wind (W)'**
  String get typeWind;

  /// No description provided for @addWind.
  ///
  /// In en, this message translates to:
  /// **'Wind (low-rise, Ch. 28)'**
  String get addWind;

  /// No description provided for @windHelp.
  ///
  /// In en, this message translates to:
  /// **'ASCE 7-22 Chapter 28 envelope procedure for the frames: all basic load cases of Figure 28.3-1 with +GCpi and -GCpi. Enter V and the exposure from your site data (for example SBC 301 or the ASCE Hazard Tool); the app never assumes them.'**
  String get windHelp;

  /// No description provided for @windSpeed.
  ///
  /// In en, this message translates to:
  /// **'Basic wind speed V ({unit})'**
  String windSpeed(String unit);

  /// No description provided for @exposure.
  ///
  /// In en, this message translates to:
  /// **'Exposure category (Section 26.7)'**
  String get exposure;

  /// No description provided for @enclosure.
  ///
  /// In en, this message translates to:
  /// **'Enclosure classification (Section 26.12)'**
  String get enclosure;

  /// No description provided for @enclosed.
  ///
  /// In en, this message translates to:
  /// **'Enclosed (GCpi ±0.18)'**
  String get enclosed;

  /// No description provided for @partiallyEnclosed.
  ///
  /// In en, this message translates to:
  /// **'Partially enclosed (GCpi ±0.55)'**
  String get partiallyEnclosed;

  /// No description provided for @partiallyOpen.
  ///
  /// In en, this message translates to:
  /// **'Partially open (GCpi ±0.18)'**
  String get partiallyOpen;

  /// No description provided for @kzt.
  ///
  /// In en, this message translates to:
  /// **'Topographic factor Kzt (Section 26.8)'**
  String get kzt;

  /// No description provided for @groundElevation.
  ///
  /// In en, this message translates to:
  /// **'Ground elevation above sea level (m), optional'**
  String get groundElevation;

  /// No description provided for @groundElevationHelp.
  ///
  /// In en, this message translates to:
  /// **'Empty means Ke = 1.0 (Section 26.9)'**
  String get groundElevationHelp;

  /// No description provided for @buildingLength.
  ///
  /// In en, this message translates to:
  /// **'Building length'**
  String get buildingLength;

  /// No description provided for @endFrame.
  ///
  /// In en, this message translates to:
  /// **'End frame (next to the end wall)'**
  String get endFrame;

  /// No description provided for @includeMinimumWind.
  ///
  /// In en, this message translates to:
  /// **'Add the minimum load of Section 28.3.6'**
  String get includeMinimumWind;

  /// No description provided for @windCasesSaved.
  ///
  /// In en, this message translates to:
  /// **'{count} wind load cases saved'**
  String windCasesSaved(int count);

  /// No description provided for @replaceWindTitle.
  ///
  /// In en, this message translates to:
  /// **'Replace the wind load cases?'**
  String get replaceWindTitle;

  /// No description provided for @replaceWindBody.
  ///
  /// In en, this message translates to:
  /// **'The existing wind load cases are replaced, and the load combinations must be generated again.'**
  String get replaceWindBody;

  /// No description provided for @includeMemberSelfWeight.
  ///
  /// In en, this message translates to:
  /// **'Include member self-weight'**
  String get includeMemberSelfWeight;

  /// No description provided for @includeMemberSelfWeightHelp.
  ///
  /// In en, this message translates to:
  /// **'The analysis adds the weight of every member with a section and material to this dead load case.'**
  String get includeMemberSelfWeightHelp;

  /// No description provided for @analysis.
  ///
  /// In en, this message translates to:
  /// **'Analysis'**
  String get analysis;

  /// No description provided for @analysisIntro.
  ///
  /// In en, this message translates to:
  /// **'Linear elastic analysis of the load cases and combinations. Results are calculated on demand and are not saved in the project file.'**
  String get analysisIntro;

  /// No description provided for @analysisNeedsLoads.
  ///
  /// In en, this message translates to:
  /// **'Add load cases (and combinations) before running the analysis.'**
  String get analysisNeedsLoads;

  /// No description provided for @secondOrder.
  ///
  /// In en, this message translates to:
  /// **'Second-order analysis (P-Δ and P-δ)'**
  String get secondOrder;

  /// No description provided for @secondOrderHelp.
  ///
  /// In en, this message translates to:
  /// **'Solves each combination on its own, so it is slower. The stiffness reductions and notional loads of the AISC Direct Analysis Method are not applied yet (Phase 5).'**
  String get secondOrderHelp;

  /// No description provided for @runAnalysis.
  ///
  /// In en, this message translates to:
  /// **'Run analysis'**
  String get runAnalysis;

  /// No description provided for @analysisRunning.
  ///
  /// In en, this message translates to:
  /// **'Running the analysis…'**
  String get analysisRunning;

  /// No description provided for @resultSet.
  ///
  /// In en, this message translates to:
  /// **'Result set'**
  String get resultSet;

  /// No description provided for @combinationsGroup.
  ///
  /// In en, this message translates to:
  /// **'Combination'**
  String get combinationsGroup;

  /// No description provided for @caseGroup.
  ///
  /// In en, this message translates to:
  /// **'Load case'**
  String get caseGroup;

  /// No description provided for @modeDeformed.
  ///
  /// In en, this message translates to:
  /// **'Deformed'**
  String get modeDeformed;

  /// No description provided for @maxDisplacementAt.
  ///
  /// In en, this message translates to:
  /// **'Max. displacement {value} at node {node}'**
  String maxDisplacementAt(String value, int node);

  /// No description provided for @equilibriumOk.
  ///
  /// In en, this message translates to:
  /// **'Equilibrium check passed (residual {ratio})'**
  String equilibriumOk(String ratio);

  /// No description provided for @equilibriumFailed.
  ///
  /// In en, this message translates to:
  /// **'Equilibrium check FAILED (residual {ratio})'**
  String equilibriumFailed(String ratio);

  /// No description provided for @secondOrderInfo.
  ///
  /// In en, this message translates to:
  /// **'Second-order: {iterations} iterations, displacement amplification {amp}'**
  String secondOrderInfo(int iterations, String amp);

  /// No description provided for @reactions.
  ///
  /// In en, this message translates to:
  /// **'Reactions'**
  String get reactions;

  /// No description provided for @node.
  ///
  /// In en, this message translates to:
  /// **'Node'**
  String get node;

  /// No description provided for @memberValues.
  ///
  /// In en, this message translates to:
  /// **'Member {id}: internal forces'**
  String memberValues(int id);

  /// No description provided for @tapMemberForValues.
  ///
  /// In en, this message translates to:
  /// **'Tap a member on the model to see its internal forces.'**
  String get tapMemberForValues;

  /// No description provided for @resultSigns.
  ///
  /// In en, this message translates to:
  /// **'N > 0 is tension. Forces are in member local axes; moment diagrams are drawn on the tension side. The deformed shape is exaggerated.'**
  String get resultSigns;

  /// No description provided for @stationX.
  ///
  /// In en, this message translates to:
  /// **'x ({unit})'**
  String stationX(String unit);

  /// No description provided for @resultsUseUnvalidated.
  ///
  /// In en, this message translates to:
  /// **'Some load cases used here are NOT VALIDATED, so these results are NOT VALIDATED either: {cases}'**
  String resultsUseUnvalidated(String cases);

  /// No description provided for @design.
  ///
  /// In en, this message translates to:
  /// **'Design'**
  String get design;

  /// No description provided for @designIntro.
  ///
  /// In en, this message translates to:
  /// **'Member design to AISC 360-22 by the Direct Analysis Method: every combination is analysed second-order with reduced stiffness and notional loads, and every member is checked at every result station.'**
  String get designIntro;

  /// No description provided for @designNeedsCombos.
  ///
  /// In en, this message translates to:
  /// **'Generate the {method} load combinations first (Loads page).'**
  String designNeedsCombos(String method);

  /// No description provided for @designLengths.
  ///
  /// In en, this message translates to:
  /// **'Buckling and unbraced lengths'**
  String get designLengths;

  /// No description provided for @designLengthsHelp.
  ///
  /// In en, this message translates to:
  /// **'Leave a field empty to use the member length. K = 1 under the Direct Analysis Method. Lateral braces are taken as equally spaced.'**
  String get designLengthsHelp;

  /// No description provided for @lcMajor.
  ///
  /// In en, this message translates to:
  /// **'Lc about x-x, in-plane ({unit})'**
  String lcMajor(String unit);

  /// No description provided for @lcMinor.
  ///
  /// In en, this message translates to:
  /// **'Lc about y-y, out-of-plane ({unit})'**
  String lcMinor(String unit);

  /// No description provided for @lbPos.
  ///
  /// In en, this message translates to:
  /// **'Lb, flange on local +z: top of beams and rafters ({unit})'**
  String lbPos(String unit);

  /// No description provided for @lbNeg.
  ///
  /// In en, this message translates to:
  /// **'Lb, flange on local −z: bottom of beams and rafters ({unit})'**
  String lbNeg(String unit);

  /// No description provided for @memberLength.
  ///
  /// In en, this message translates to:
  /// **'member length'**
  String get memberLength;

  /// No description provided for @serviceabilityLimits.
  ///
  /// In en, this message translates to:
  /// **'Serviceability limits (project criteria)'**
  String get serviceabilityLimits;

  /// No description provided for @serviceabilityHelp.
  ///
  /// In en, this message translates to:
  /// **'AISC 360-22 and ASCE 7-22 give no numerical limits for these checks: enter your project\'s criteria.'**
  String get serviceabilityHelp;

  /// No description provided for @verticalRatio.
  ///
  /// In en, this message translates to:
  /// **'Vertical deflection under L, Lr, S: length / '**
  String get verticalRatio;

  /// No description provided for @driftRatio.
  ///
  /// In en, this message translates to:
  /// **'Column drift under W: height / '**
  String get driftRatio;

  /// No description provided for @windFactor.
  ///
  /// In en, this message translates to:
  /// **'Factor on W cases for drift'**
  String get windFactor;

  /// No description provided for @runDesign.
  ///
  /// In en, this message translates to:
  /// **'Run design'**
  String get runDesign;

  /// No description provided for @designRunning.
  ///
  /// In en, this message translates to:
  /// **'Analysing every combination and checking the members…'**
  String get designRunning;

  /// No description provided for @designSummary.
  ///
  /// In en, this message translates to:
  /// **'{pass} pass · {fail} fail · {other} not checked'**
  String designSummary(int pass, int fail, int other);

  /// No description provided for @checkTension.
  ///
  /// In en, this message translates to:
  /// **'Tension'**
  String get checkTension;

  /// No description provided for @checkCompression.
  ///
  /// In en, this message translates to:
  /// **'Compression'**
  String get checkCompression;

  /// No description provided for @checkFlexureMajor.
  ///
  /// In en, this message translates to:
  /// **'Flexure x-x'**
  String get checkFlexureMajor;

  /// No description provided for @checkFlexureMinor.
  ///
  /// In en, this message translates to:
  /// **'Flexure y-y'**
  String get checkFlexureMinor;

  /// No description provided for @checkShearMajor.
  ///
  /// In en, this message translates to:
  /// **'Shear, web'**
  String get checkShearMajor;

  /// No description provided for @checkShearMinor.
  ///
  /// In en, this message translates to:
  /// **'Shear, flanges'**
  String get checkShearMinor;

  /// No description provided for @checkCombined.
  ///
  /// In en, this message translates to:
  /// **'Axial + flexure'**
  String get checkCombined;

  /// No description provided for @statusPass.
  ///
  /// In en, this message translates to:
  /// **'PASS'**
  String get statusPass;

  /// No description provided for @statusFail.
  ///
  /// In en, this message translates to:
  /// **'FAIL'**
  String get statusFail;

  /// No description provided for @statusNotChecked.
  ///
  /// In en, this message translates to:
  /// **'NOT CHECKED'**
  String get statusNotChecked;

  /// No description provided for @statusError.
  ///
  /// In en, this message translates to:
  /// **'ERROR'**
  String get statusError;

  /// No description provided for @checkAt.
  ///
  /// In en, this message translates to:
  /// **'{combination}, x = {x}'**
  String checkAt(String combination, String x);

  /// No description provided for @serviceability.
  ///
  /// In en, this message translates to:
  /// **'Serviceability'**
  String get serviceability;

  /// No description provided for @deflectionVertical.
  ///
  /// In en, this message translates to:
  /// **'Vertical'**
  String get deflectionVertical;

  /// No description provided for @deflectionDrift.
  ///
  /// In en, this message translates to:
  /// **'Drift'**
  String get deflectionDrift;

  /// No description provided for @designLegend.
  ///
  /// In en, this message translates to:
  /// **'Green ≤ 0.9 · orange 0.9–1.0 · red > 1.0 or error · grey not checked'**
  String get designLegend;

  /// No description provided for @designRuns.
  ///
  /// In en, this message translates to:
  /// **'{count} second-order analyses'**
  String designRuns(int count);

  /// No description provided for @designLengthsSaved.
  ///
  /// In en, this message translates to:
  /// **'Design lengths saved'**
  String get designLengthsSaved;

  /// No description provided for @purlins.
  ///
  /// In en, this message translates to:
  /// **'Purlins and girts'**
  String get purlins;

  /// No description provided for @purlinsSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Cold-formed C and Z sections, AISI S100-16'**
  String get purlinsSubtitle;

  /// No description provided for @purlinsIntro.
  ///
  /// In en, this message translates to:
  /// **'Simple-span design of a cold-formed roof purlin or wall girt to AISI S100-16 (2020) by the Direct Strength Method. Local and distortional buckling are found by the finite strip method. Site wind values are entered by you.'**
  String get purlinsIntro;

  /// No description provided for @purlinRoof.
  ///
  /// In en, this message translates to:
  /// **'Roof purlin'**
  String get purlinRoof;

  /// No description provided for @purlinWall.
  ///
  /// In en, this message translates to:
  /// **'Wall girt'**
  String get purlinWall;

  /// No description provided for @cfLippedC.
  ///
  /// In en, this message translates to:
  /// **'Lipped C'**
  String get cfLippedC;

  /// No description provided for @cfLippedZ.
  ///
  /// In en, this message translates to:
  /// **'Lipped Z'**
  String get cfLippedZ;

  /// No description provided for @cfDepth.
  ///
  /// In en, this message translates to:
  /// **'Depth D'**
  String get cfDepth;

  /// No description provided for @cfFlange.
  ///
  /// In en, this message translates to:
  /// **'Flange width B'**
  String get cfFlange;

  /// No description provided for @cfLip.
  ///
  /// In en, this message translates to:
  /// **'Lip'**
  String get cfLip;

  /// No description provided for @cfThickness.
  ///
  /// In en, this message translates to:
  /// **'Thickness t'**
  String get cfThickness;

  /// No description provided for @cfRadius.
  ///
  /// In en, this message translates to:
  /// **'Inner bend radius R'**
  String get cfRadius;

  /// No description provided for @purlinSpacing.
  ///
  /// In en, this message translates to:
  /// **'Spacing (tributary width)'**
  String get purlinSpacing;

  /// No description provided for @bridgingLines.
  ///
  /// In en, this message translates to:
  /// **'Bridging lines per span'**
  String get bridgingLines;

  /// No description provided for @loadsUnfactored.
  ///
  /// In en, this message translates to:
  /// **'Loads (unfactored, on the cladding surface)'**
  String get loadsUnfactored;

  /// No description provided for @deadCladding.
  ///
  /// In en, this message translates to:
  /// **'Dead load: cladding and services, without self-weight'**
  String get deadCladding;

  /// No description provided for @roofLive.
  ///
  /// In en, this message translates to:
  /// **'Roof live load Lr'**
  String get roofLive;

  /// No description provided for @windToward.
  ///
  /// In en, this message translates to:
  /// **'Wind toward the cladding (0 or more)'**
  String get windToward;

  /// No description provided for @windAway.
  ///
  /// In en, this message translates to:
  /// **'Wind away from the cladding (0 or less)'**
  String get windAway;

  /// No description provided for @windCcHelper.
  ///
  /// In en, this message translates to:
  /// **'Wind pressures from ASCE 7-22 Chapter 30'**
  String get windCcHelper;

  /// No description provided for @windCcHelp.
  ///
  /// In en, this message translates to:
  /// **'Components and cladding, Part 1 (h up to 18.3 m). The effective wind area is the span times the larger of the spacing and span / 3. Pick the zone the member is in to fill both wind pressures.'**
  String get windCcHelp;

  /// No description provided for @calculatePressures.
  ///
  /// In en, this message translates to:
  /// **'Calculate pressures'**
  String get calculatePressures;

  /// No description provided for @windZone.
  ///
  /// In en, this message translates to:
  /// **'Zone {zone}'**
  String windZone(String zone);

  /// No description provided for @rMethod.
  ///
  /// In en, this message translates to:
  /// **'Uplift by the R method (Section I6.2.1)'**
  String get rMethod;

  /// No description provided for @rMethodHelp.
  ///
  /// In en, this message translates to:
  /// **'Use only when the through-fastened panel and fastener conditions of Section I6.2.1 are met. Otherwise uplift is checked for lateral-torsional buckling between bridging lines.'**
  String get rMethodHelp;

  /// No description provided for @insulationThickness.
  ///
  /// In en, this message translates to:
  /// **'Insulation thickness'**
  String get insulationThickness;

  /// No description provided for @deflectionLimitLive.
  ///
  /// In en, this message translates to:
  /// **'Deflection limit under Lr: span /'**
  String get deflectionLimitLive;

  /// No description provided for @deflectionLimitWind.
  ///
  /// In en, this message translates to:
  /// **'Deflection limit under wind: span /'**
  String get deflectionLimitWind;

  /// No description provided for @purlinSaved.
  ///
  /// In en, this message translates to:
  /// **'Purlin inputs saved'**
  String get purlinSaved;

  /// No description provided for @checkSection.
  ///
  /// In en, this message translates to:
  /// **'Check section'**
  String get checkSection;

  /// No description provided for @purlinScope.
  ///
  /// In en, this message translates to:
  /// **'Not covered: continuous or lapped spans, web crippling at the supports (G5), wind on roofs steeper than 27°, and the rotational restraint of the sheeting.'**
  String get purlinScope;

  /// No description provided for @checkFlexureIn.
  ///
  /// In en, this message translates to:
  /// **'Bending, load toward the cladding'**
  String get checkFlexureIn;

  /// No description provided for @checkFlexureOut.
  ///
  /// In en, this message translates to:
  /// **'Bending, load away from the cladding'**
  String get checkFlexureOut;

  /// No description provided for @checkShear.
  ///
  /// In en, this message translates to:
  /// **'Shear'**
  String get checkShear;

  /// No description provided for @checkBendingShear.
  ///
  /// In en, this message translates to:
  /// **'Bending and shear'**
  String get checkBendingShear;

  /// No description provided for @checkDeflection.
  ///
  /// In en, this message translates to:
  /// **'Deflection'**
  String get checkDeflection;

  /// No description provided for @elasticBuckling.
  ///
  /// In en, this message translates to:
  /// **'Elastic buckling (finite strip method)'**
  String get elasticBuckling;

  /// No description provided for @statusNotApplicable.
  ///
  /// In en, this message translates to:
  /// **'NOT APPLICABLE'**
  String get statusNotApplicable;

  /// No description provided for @notesTitle.
  ///
  /// In en, this message translates to:
  /// **'Notes'**
  String get notesTitle;

  /// No description provided for @mustBeNonNegative.
  ///
  /// In en, this message translates to:
  /// **'Must be 0 or more'**
  String get mustBeNonNegative;

  /// No description provided for @mustBeNonPositive.
  ///
  /// In en, this message translates to:
  /// **'Must be 0 or less'**
  String get mustBeNonPositive;

  /// No description provided for @roofAngle.
  ///
  /// In en, this message translates to:
  /// **'Roof angle (°)'**
  String get roofAngle;

  /// No description provided for @windDeflectionFactor.
  ///
  /// In en, this message translates to:
  /// **'Factor on wind for deflection (0 to 1)'**
  String get windDeflectionFactor;

  /// No description provided for @mustBeAtMostOne.
  ///
  /// In en, this message translates to:
  /// **'Must be 1 or less'**
  String get mustBeAtMostOne;

  /// No description provided for @connections.
  ///
  /// In en, this message translates to:
  /// **'Connections'**
  String get connections;

  /// No description provided for @connectionsSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Shear tab, brace gusset, base plate and end plate'**
  String get connectionsSubtitle;

  /// No description provided for @connectionsIntro.
  ///
  /// In en, this message translates to:
  /// **'Connection design to AISC 360-22 Chapter J, AISC Design Guides 1 and 4 and ACI 318-19 Chapter 17. Enter the required forces from the analysis (factored for LRFD, service-level combinations for ASD). A limit state that is not implemented is listed as NOT IMPLEMENTED and the connection is marked INCOMPLETE.'**
  String get connectionsIntro;

  /// No description provided for @connShearTab.
  ///
  /// In en, this message translates to:
  /// **'Shear tab'**
  String get connShearTab;

  /// No description provided for @connGusset.
  ///
  /// In en, this message translates to:
  /// **'Brace gusset'**
  String get connGusset;

  /// No description provided for @connBasePlate.
  ///
  /// In en, this message translates to:
  /// **'Base plate'**
  String get connBasePlate;

  /// No description provided for @connForces.
  ///
  /// In en, this message translates to:
  /// **'Required forces'**
  String get connForces;

  /// No description provided for @connBolts.
  ///
  /// In en, this message translates to:
  /// **'Bolts'**
  String get connBolts;

  /// No description provided for @connPlates.
  ///
  /// In en, this message translates to:
  /// **'Plates and members'**
  String get connPlates;

  /// No description provided for @connWelds.
  ///
  /// In en, this message translates to:
  /// **'Welds'**
  String get connWelds;

  /// No description provided for @connConcrete.
  ///
  /// In en, this message translates to:
  /// **'Concrete support'**
  String get connConcrete;

  /// No description provided for @connRods.
  ///
  /// In en, this message translates to:
  /// **'Anchor rods'**
  String get connRods;

  /// No description provided for @basePlateScope.
  ///
  /// In en, this message translates to:
  /// **'Pinned base of an I-section column (axial force and shear, no moment). Rods in two lines, one on each side of the web. Anchorage in concrete (ACI 318-19 Chapter 17) uses factored loads, so it is checked with LRFD only.'**
  String get basePlateScope;

  /// No description provided for @checkConnection.
  ///
  /// In en, this message translates to:
  /// **'Check connection'**
  String get checkConnection;

  /// No description provided for @connectionSaved.
  ///
  /// In en, this message translates to:
  /// **'Connection inputs saved'**
  String get connectionSaved;

  /// No description provided for @statusIncomplete.
  ///
  /// In en, this message translates to:
  /// **'INCOMPLETE'**
  String get statusIncomplete;

  /// No description provided for @cfShear.
  ///
  /// In en, this message translates to:
  /// **'Shear V'**
  String get cfShear;

  /// No description provided for @cfTension.
  ///
  /// In en, this message translates to:
  /// **'Tension'**
  String get cfTension;

  /// No description provided for @cfCompression.
  ///
  /// In en, this message translates to:
  /// **'Compression'**
  String get cfCompression;

  /// No description provided for @cfBolt.
  ///
  /// In en, this message translates to:
  /// **'Bolt size'**
  String get cfBolt;

  /// No description provided for @cfBoltGroup.
  ///
  /// In en, this message translates to:
  /// **'Bolt group (Table J3.2)'**
  String get cfBoltGroup;

  /// No description provided for @cfThreadsExcluded.
  ///
  /// In en, this message translates to:
  /// **'Threads excluded from the shear planes'**
  String get cfThreadsExcluded;

  /// No description provided for @cfBoltsInLine.
  ///
  /// In en, this message translates to:
  /// **'Number of bolts'**
  String get cfBoltsInLine;

  /// No description provided for @cfPitch.
  ///
  /// In en, this message translates to:
  /// **'Bolt spacing'**
  String get cfPitch;

  /// No description provided for @cfGauge.
  ///
  /// In en, this message translates to:
  /// **'Spacing between bolt lines'**
  String get cfGauge;

  /// No description provided for @cfLines.
  ///
  /// In en, this message translates to:
  /// **'Bolt lines across the force'**
  String get cfLines;

  /// No description provided for @cfBoltsPerLine.
  ///
  /// In en, this message translates to:
  /// **'Bolts per line'**
  String get cfBoltsPerLine;

  /// No description provided for @cfShearPlanes.
  ///
  /// In en, this message translates to:
  /// **'Shear planes'**
  String get cfShearPlanes;

  /// No description provided for @cfSlipCritical.
  ///
  /// In en, this message translates to:
  /// **'Slip-critical (J3.9)'**
  String get cfSlipCritical;

  /// No description provided for @cfSurface.
  ///
  /// In en, this message translates to:
  /// **'Faying surface class'**
  String get cfSurface;

  /// No description provided for @cfDeformation.
  ///
  /// In en, this message translates to:
  /// **'Hole deformation at service load is a design consideration'**
  String get cfDeformation;

  /// No description provided for @cfPlateThickness.
  ///
  /// In en, this message translates to:
  /// **'Plate thickness'**
  String get cfPlateThickness;

  /// No description provided for @cfPlateMaterial.
  ///
  /// In en, this message translates to:
  /// **'Plate material'**
  String get cfPlateMaterial;

  /// No description provided for @cfEdgeVertical.
  ///
  /// In en, this message translates to:
  /// **'Plate top and bottom edge distance'**
  String get cfEdgeVertical;

  /// No description provided for @cfEdgePlate.
  ///
  /// In en, this message translates to:
  /// **'Plate edge beyond the bolt line'**
  String get cfEdgePlate;

  /// No description provided for @cfWeldToBolts.
  ///
  /// In en, this message translates to:
  /// **'Weld line to bolt line, a'**
  String get cfWeldToBolts;

  /// No description provided for @cfBeamWeb.
  ///
  /// In en, this message translates to:
  /// **'Beam web thickness tw'**
  String get cfBeamWeb;

  /// No description provided for @cfBeamMaterial.
  ///
  /// In en, this message translates to:
  /// **'Beam material'**
  String get cfBeamMaterial;

  /// No description provided for @cfEdgeBeam.
  ///
  /// In en, this message translates to:
  /// **'Beam end to bolt line'**
  String get cfEdgeBeam;

  /// No description provided for @cfSupportThickness.
  ///
  /// In en, this message translates to:
  /// **'Thickness of the support'**
  String get cfSupportThickness;

  /// No description provided for @cfGussetThickness.
  ///
  /// In en, this message translates to:
  /// **'Gusset thickness'**
  String get cfGussetThickness;

  /// No description provided for @cfGussetMaterial.
  ///
  /// In en, this message translates to:
  /// **'Gusset material'**
  String get cfGussetMaterial;

  /// No description provided for @cfEdgeEnd.
  ///
  /// In en, this message translates to:
  /// **'Gusset end distance'**
  String get cfEdgeEnd;

  /// No description provided for @cfEdgeSide.
  ///
  /// In en, this message translates to:
  /// **'Side edge distance (one line)'**
  String get cfEdgeSide;

  /// No description provided for @cfUnbracedLength.
  ///
  /// In en, this message translates to:
  /// **'Gusset unbraced length L'**
  String get cfUnbracedLength;

  /// No description provided for @cfKFactor.
  ///
  /// In en, this message translates to:
  /// **'Effective length factor K'**
  String get cfKFactor;

  /// No description provided for @cfBraceThickness.
  ///
  /// In en, this message translates to:
  /// **'Brace connected element thickness'**
  String get cfBraceThickness;

  /// No description provided for @cfBraceMaterial.
  ///
  /// In en, this message translates to:
  /// **'Brace material'**
  String get cfBraceMaterial;

  /// No description provided for @cfBraceEdgeEnd.
  ///
  /// In en, this message translates to:
  /// **'Brace end distance'**
  String get cfBraceEdgeEnd;

  /// No description provided for @cfWeld.
  ///
  /// In en, this message translates to:
  /// **'Fillet weld size'**
  String get cfWeld;

  /// No description provided for @cfWeldLength.
  ///
  /// In en, this message translates to:
  /// **'Weld length each side'**
  String get cfWeldLength;

  /// No description provided for @cfWeldAngle.
  ///
  /// In en, this message translates to:
  /// **'Angle between force and weld (°)'**
  String get cfWeldAngle;

  /// No description provided for @cfFexx.
  ///
  /// In en, this message translates to:
  /// **'Electrode strength FEXX'**
  String get cfFexx;

  /// No description provided for @cfPlateB.
  ///
  /// In en, this message translates to:
  /// **'Plate width B'**
  String get cfPlateB;

  /// No description provided for @cfPlateN.
  ///
  /// In en, this message translates to:
  /// **'Plate length N'**
  String get cfPlateN;

  /// No description provided for @cfPedestalB.
  ///
  /// In en, this message translates to:
  /// **'Concrete support width'**
  String get cfPedestalB;

  /// No description provided for @cfPedestalN.
  ///
  /// In en, this message translates to:
  /// **'Concrete support length'**
  String get cfPedestalN;

  /// No description provided for @cfFc.
  ///
  /// In en, this message translates to:
  /// **'Concrete strength f\'c'**
  String get cfFc;

  /// No description provided for @cfRods.
  ///
  /// In en, this message translates to:
  /// **'Number of anchor rods'**
  String get cfRods;

  /// No description provided for @cfRodDiameter.
  ///
  /// In en, this message translates to:
  /// **'Rod diameter'**
  String get cfRodDiameter;

  /// No description provided for @cfRodGrade.
  ///
  /// In en, this message translates to:
  /// **'Rod grade'**
  String get cfRodGrade;

  /// No description provided for @cfShearByRods.
  ///
  /// In en, this message translates to:
  /// **'Shear taken by the anchor rods'**
  String get cfShearByRods;

  /// No description provided for @ccBolts.
  ///
  /// In en, this message translates to:
  /// **'Bolts: shear, bearing and tearout'**
  String get ccBolts;

  /// No description provided for @ccSlip.
  ///
  /// In en, this message translates to:
  /// **'Slip resistance'**
  String get ccSlip;

  /// No description provided for @ccPlateShearYielding.
  ///
  /// In en, this message translates to:
  /// **'Plate shear yielding'**
  String get ccPlateShearYielding;

  /// No description provided for @ccPlateShearRupture.
  ///
  /// In en, this message translates to:
  /// **'Plate shear rupture'**
  String get ccPlateShearRupture;

  /// No description provided for @ccBlockShear.
  ///
  /// In en, this message translates to:
  /// **'Block shear'**
  String get ccBlockShear;

  /// No description provided for @ccBraceBlockShear.
  ///
  /// In en, this message translates to:
  /// **'Block shear of the brace'**
  String get ccBraceBlockShear;

  /// No description provided for @ccPlateFlexYielding.
  ///
  /// In en, this message translates to:
  /// **'Plate flexure (yielding or lateral-torsional buckling)'**
  String get ccPlateFlexYielding;

  /// No description provided for @ccPlateFlexRupture.
  ///
  /// In en, this message translates to:
  /// **'Plate flexural rupture'**
  String get ccPlateFlexRupture;

  /// No description provided for @ccTensionYielding.
  ///
  /// In en, this message translates to:
  /// **'Gusset tensile yielding (Whitmore)'**
  String get ccTensionYielding;

  /// No description provided for @ccTensionRupture.
  ///
  /// In en, this message translates to:
  /// **'Gusset tensile rupture (Whitmore)'**
  String get ccTensionRupture;

  /// No description provided for @ccCompression.
  ///
  /// In en, this message translates to:
  /// **'Gusset compression'**
  String get ccCompression;

  /// No description provided for @ccWeld.
  ///
  /// In en, this message translates to:
  /// **'Weld'**
  String get ccWeld;

  /// No description provided for @ccConcreteBearing.
  ///
  /// In en, this message translates to:
  /// **'Concrete bearing'**
  String get ccConcreteBearing;

  /// No description provided for @ccRodTension.
  ///
  /// In en, this message translates to:
  /// **'Anchor rod tension'**
  String get ccRodTension;

  /// No description provided for @ccRodShear.
  ///
  /// In en, this message translates to:
  /// **'Anchor rod shear'**
  String get ccRodShear;

  /// No description provided for @ccRodCombined.
  ///
  /// In en, this message translates to:
  /// **'Anchor rod tension with shear'**
  String get ccRodCombined;

  /// No description provided for @endPlateScope.
  ///
  /// In en, this message translates to:
  /// **'Extended end plate (AISC Design Guide 4, thick plate): rafter to column flange (knee) or rafter to rafter (splice). Moment and shear only; axial force in the rafter is not included.'**
  String get endPlateScope;

  /// No description provided for @connEndPlate.
  ///
  /// In en, this message translates to:
  /// **'End plate'**
  String get connEndPlate;

  /// No description provided for @connBeam.
  ///
  /// In en, this message translates to:
  /// **'Beam (rafter)'**
  String get connBeam;

  /// No description provided for @connColumn.
  ///
  /// In en, this message translates to:
  /// **'Column'**
  String get connColumn;

  /// No description provided for @cfConfiguration.
  ///
  /// In en, this message translates to:
  /// **'Configuration (4E, 4ES, 8ES)'**
  String get cfConfiguration;

  /// No description provided for @cfMoment.
  ///
  /// In en, this message translates to:
  /// **'Moment at the column face'**
  String get cfMoment;

  /// No description provided for @cfBeamDepth.
  ///
  /// In en, this message translates to:
  /// **'Beam depth d'**
  String get cfBeamDepth;

  /// No description provided for @cfBeamFlangeWidth.
  ///
  /// In en, this message translates to:
  /// **'Beam flange width bf'**
  String get cfBeamFlangeWidth;

  /// No description provided for @cfBeamFlangeThickness.
  ///
  /// In en, this message translates to:
  /// **'Beam flange thickness tf'**
  String get cfBeamFlangeThickness;

  /// No description provided for @cfEndPlateWidth.
  ///
  /// In en, this message translates to:
  /// **'End plate width bp'**
  String get cfEndPlateWidth;

  /// No description provided for @cfPfOuter.
  ///
  /// In en, this message translates to:
  /// **'Flange to outer bolt row pfo'**
  String get cfPfOuter;

  /// No description provided for @cfPfInner.
  ///
  /// In en, this message translates to:
  /// **'Flange to inner bolt row pfi'**
  String get cfPfInner;

  /// No description provided for @cfEdgeDe.
  ///
  /// In en, this message translates to:
  /// **'Outer bolt row to plate edge de'**
  String get cfEdgeDe;

  /// No description provided for @cfPb.
  ///
  /// In en, this message translates to:
  /// **'Spacing of bolt rows pb (8ES)'**
  String get cfPb;

  /// No description provided for @cfStiffenerThickness.
  ///
  /// In en, this message translates to:
  /// **'End plate stiffener thickness (4ES, 8ES)'**
  String get cfStiffenerThickness;

  /// No description provided for @cfStiffenerMaterial.
  ///
  /// In en, this message translates to:
  /// **'Stiffener material'**
  String get cfStiffenerMaterial;

  /// No description provided for @cfFlangeWeld.
  ///
  /// In en, this message translates to:
  /// **'Flange fillet weld (0 = full penetration)'**
  String get cfFlangeWeld;

  /// No description provided for @cfWebWeld.
  ///
  /// In en, this message translates to:
  /// **'Web fillet weld (both sides)'**
  String get cfWebWeld;

  /// No description provided for @cfSplice.
  ///
  /// In en, this message translates to:
  /// **'Splice to an identical end plate (no column)'**
  String get cfSplice;

  /// No description provided for @cfColumnDepth.
  ///
  /// In en, this message translates to:
  /// **'Column depth dc'**
  String get cfColumnDepth;

  /// No description provided for @cfColumnFlangeWidth.
  ///
  /// In en, this message translates to:
  /// **'Column flange width bfc'**
  String get cfColumnFlangeWidth;

  /// No description provided for @cfColumnFlangeThickness.
  ///
  /// In en, this message translates to:
  /// **'Column flange thickness tfc'**
  String get cfColumnFlangeThickness;

  /// No description provided for @cfColumnWeb.
  ///
  /// In en, this message translates to:
  /// **'Column web thickness twc'**
  String get cfColumnWeb;

  /// No description provided for @cfColumnK.
  ///
  /// In en, this message translates to:
  /// **'Column kc (flange face to web fillet / weld toe)'**
  String get cfColumnK;

  /// No description provided for @cfColumnMaterial.
  ///
  /// In en, this message translates to:
  /// **'Column material'**
  String get cfColumnMaterial;

  /// No description provided for @cfColumnStiffened.
  ///
  /// In en, this message translates to:
  /// **'Column stiffeners (continuity plates)'**
  String get cfColumnStiffened;

  /// No description provided for @cfColumnStiffenerThickness.
  ///
  /// In en, this message translates to:
  /// **'Column stiffener thickness'**
  String get cfColumnStiffenerThickness;

  /// No description provided for @cfNearColumnTop.
  ///
  /// In en, this message translates to:
  /// **'Beam flange closer than dc to the column top'**
  String get cfNearColumnTop;

  /// No description provided for @cfColumnAxial.
  ///
  /// In en, this message translates to:
  /// **'Column axial force'**
  String get cfColumnAxial;

  /// No description provided for @cfColDepth.
  ///
  /// In en, this message translates to:
  /// **'Column depth d'**
  String get cfColDepth;

  /// No description provided for @cfColFlangeWidth.
  ///
  /// In en, this message translates to:
  /// **'Column flange width bf'**
  String get cfColFlangeWidth;

  /// No description provided for @cfColWeb.
  ///
  /// In en, this message translates to:
  /// **'Column web thickness tw'**
  String get cfColWeb;

  /// No description provided for @cfRodGauge.
  ///
  /// In en, this message translates to:
  /// **'Rod gauge across the web'**
  String get cfRodGauge;

  /// No description provided for @cfRodPitch.
  ///
  /// In en, this message translates to:
  /// **'Rod spacing along the web'**
  String get cfRodPitch;

  /// No description provided for @cfEmbedment.
  ///
  /// In en, this message translates to:
  /// **'Effective embedment hef'**
  String get cfEmbedment;

  /// No description provided for @cfBearingArea.
  ///
  /// In en, this message translates to:
  /// **'Net bearing area of nut / head Abrg'**
  String get cfBearingArea;

  /// No description provided for @cfCracked.
  ///
  /// In en, this message translates to:
  /// **'Cracked concrete at service loads'**
  String get cfCracked;

  /// No description provided for @cfSupplementary.
  ///
  /// In en, this message translates to:
  /// **'Supplementary reinforcement present'**
  String get cfSupplementary;

  /// No description provided for @cfGroutPad.
  ///
  /// In en, this message translates to:
  /// **'Built-up grout pad'**
  String get cfGroutPad;

  /// No description provided for @cfConcreteDepth.
  ///
  /// In en, this message translates to:
  /// **'Concrete depth ha'**
  String get cfConcreteDepth;

  /// No description provided for @cfShearAlongN.
  ///
  /// In en, this message translates to:
  /// **'Shear along the plate length N'**
  String get cfShearAlongN;

  /// No description provided for @ccBoltRupture.
  ///
  /// In en, this message translates to:
  /// **'Bolt rupture without prying'**
  String get ccBoltRupture;

  /// No description provided for @ccEndPlateYielding.
  ///
  /// In en, this message translates to:
  /// **'End plate yielding (thick plate)'**
  String get ccEndPlateYielding;

  /// No description provided for @ccExtShearYielding.
  ///
  /// In en, this message translates to:
  /// **'Extension shear yielding'**
  String get ccExtShearYielding;

  /// No description provided for @ccExtShearRupture.
  ///
  /// In en, this message translates to:
  /// **'Extension shear rupture'**
  String get ccExtShearRupture;

  /// No description provided for @ccStiffenerThickness.
  ///
  /// In en, this message translates to:
  /// **'Stiffener thickness'**
  String get ccStiffenerThickness;

  /// No description provided for @ccStiffenerBuckling.
  ///
  /// In en, this message translates to:
  /// **'Stiffener local buckling'**
  String get ccStiffenerBuckling;

  /// No description provided for @ccBoltShear.
  ///
  /// In en, this message translates to:
  /// **'Compression bolts in shear'**
  String get ccBoltShear;

  /// No description provided for @ccPlateBearing.
  ///
  /// In en, this message translates to:
  /// **'Bolt bearing on the end plate'**
  String get ccPlateBearing;

  /// No description provided for @ccColumnFlangeBearing.
  ///
  /// In en, this message translates to:
  /// **'Bolt bearing on the column flange'**
  String get ccColumnFlangeBearing;

  /// No description provided for @ccFlangeWeld.
  ///
  /// In en, this message translates to:
  /// **'Flange weld'**
  String get ccFlangeWeld;

  /// No description provided for @ccWebWeldTension.
  ///
  /// In en, this message translates to:
  /// **'Web weld near the tension bolts'**
  String get ccWebWeldTension;

  /// No description provided for @ccWebWeldShear.
  ///
  /// In en, this message translates to:
  /// **'Web weld in shear'**
  String get ccWebWeldShear;

  /// No description provided for @ccColumnFlangeYielding.
  ///
  /// In en, this message translates to:
  /// **'Column flange yielding'**
  String get ccColumnFlangeYielding;

  /// No description provided for @ccColumnWebYielding.
  ///
  /// In en, this message translates to:
  /// **'Column web local yielding'**
  String get ccColumnWebYielding;

  /// No description provided for @ccColumnWebBuckling.
  ///
  /// In en, this message translates to:
  /// **'Column web buckling'**
  String get ccColumnWebBuckling;

  /// No description provided for @ccColumnWebCrippling.
  ///
  /// In en, this message translates to:
  /// **'Column web crippling'**
  String get ccColumnWebCrippling;

  /// No description provided for @ccPanelZone.
  ///
  /// In en, this message translates to:
  /// **'Panel zone shear'**
  String get ccPanelZone;

  /// No description provided for @ccPlateBendingCompression.
  ///
  /// In en, this message translates to:
  /// **'Base plate bending (bearing)'**
  String get ccPlateBendingCompression;

  /// No description provided for @ccPlateBendingUplift.
  ///
  /// In en, this message translates to:
  /// **'Base plate bending (uplift)'**
  String get ccPlateBendingUplift;

  /// No description provided for @ccAnchorSteelTension.
  ///
  /// In en, this message translates to:
  /// **'Anchor steel in tension (ACI)'**
  String get ccAnchorSteelTension;

  /// No description provided for @ccAnchorBreakoutTension.
  ///
  /// In en, this message translates to:
  /// **'Concrete breakout in tension'**
  String get ccAnchorBreakoutTension;

  /// No description provided for @ccAnchorPullout.
  ///
  /// In en, this message translates to:
  /// **'Anchor pullout'**
  String get ccAnchorPullout;

  /// No description provided for @ccAnchorSideBlowout.
  ///
  /// In en, this message translates to:
  /// **'Side-face blowout'**
  String get ccAnchorSideBlowout;

  /// No description provided for @ccAnchorSteelShear.
  ///
  /// In en, this message translates to:
  /// **'Anchor steel in shear (ACI)'**
  String get ccAnchorSteelShear;

  /// No description provided for @ccAnchorBreakoutShear.
  ///
  /// In en, this message translates to:
  /// **'Concrete breakout in shear'**
  String get ccAnchorBreakoutShear;

  /// No description provided for @ccAnchorPryout.
  ///
  /// In en, this message translates to:
  /// **'Concrete pryout'**
  String get ccAnchorPryout;

  /// No description provided for @ccAnchorInteraction.
  ///
  /// In en, this message translates to:
  /// **'Tension and shear interaction (ACI 17.8)'**
  String get ccAnchorInteraction;

  /// No description provided for @drawingsSubtitle.
  ///
  /// In en, this message translates to:
  /// **'GA drawings, schedules and connection details: PDF, DXF, SVG, PNG'**
  String get drawingsSubtitle;

  /// No description provided for @drawingsIntro.
  ///
  /// In en, this message translates to:
  /// **'Drawings are generated from the saved project. Save your changes before you preview or export.'**
  String get drawingsIntro;

  /// No description provided for @drawingsKindGa.
  ///
  /// In en, this message translates to:
  /// **'General arrangement'**
  String get drawingsKindGa;

  /// No description provided for @drawingsKindSchedule.
  ///
  /// In en, this message translates to:
  /// **'Schedules'**
  String get drawingsKindSchedule;

  /// No description provided for @drawingsKindDetail.
  ///
  /// In en, this message translates to:
  /// **'Connection details'**
  String get drawingsKindDetail;

  /// No description provided for @drawingNotAvailable.
  ///
  /// In en, this message translates to:
  /// **'Not available'**
  String get drawingNotAvailable;

  /// No description provided for @drawingSheetOf.
  ///
  /// In en, this message translates to:
  /// **'Sheet {n} of {count}'**
  String drawingSheetOf(int n, int count);

  /// No description provided for @drawingExportSet.
  ///
  /// In en, this message translates to:
  /// **'Export full set (PDF)'**
  String get drawingExportSet;

  /// No description provided for @drawingSaved.
  ///
  /// In en, this message translates to:
  /// **'Saved {name}'**
  String drawingSaved(String name);

  /// No description provided for @drawingSelect.
  ///
  /// In en, this message translates to:
  /// **'Select a drawing to preview it'**
  String get drawingSelect;

  /// No description provided for @drawingPreviewZoom.
  ///
  /// In en, this message translates to:
  /// **'Pinch or scroll to zoom'**
  String get drawingPreviewZoom;

  /// No description provided for @drawingsReviewNote.
  ///
  /// In en, this message translates to:
  /// **'For review only: not for construction until checked and approved by the engineer of record.'**
  String get drawingsReviewNote;

  /// No description provided for @reportsSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Calculation report (PDF) with every result traceable to its combination and clause'**
  String get reportsSubtitle;

  /// No description provided for @reportIntro.
  ///
  /// In en, this message translates to:
  /// **'The report is generated from the saved project. The engine runs the analysis and the member, purlin and connection designs again, so save your changes first. Large 3D models take a few seconds.'**
  String get reportIntro;

  /// No description provided for @reportContents.
  ///
  /// In en, this message translates to:
  /// **'Contents'**
  String get reportContents;

  /// No description provided for @reportContentsList.
  ///
  /// In en, this message translates to:
  /// **'Cover and contents, project information, codes, assumptions, geometry, materials, sections, loads (wind, snow, seismic), combinations, analysis method, reactions, displacements, force diagrams (N, V, M, T), member design with governing checks, purlins and girts, connections, demand/capacity ratios, deflection checks, drawings, limitations and final summary.'**
  String get reportContentsList;

  /// No description provided for @reportIncludeDrawings.
  ///
  /// In en, this message translates to:
  /// **'Attach the drawings'**
  String get reportIncludeDrawings;

  /// No description provided for @reportIncludeDrawingsHelp.
  ///
  /// In en, this message translates to:
  /// **'Adds the available drawing sheets as A3 pages at the end'**
  String get reportIncludeDrawingsHelp;

  /// No description provided for @reportGenerate.
  ///
  /// In en, this message translates to:
  /// **'Generate report (PDF)'**
  String get reportGenerate;

  /// No description provided for @reportGenerating.
  ///
  /// In en, this message translates to:
  /// **'Generating...'**
  String get reportGenerating;

  /// No description provided for @reportStatusPass.
  ///
  /// In en, this message translates to:
  /// **'All checked items pass'**
  String get reportStatusPass;

  /// No description provided for @reportStatusFail.
  ///
  /// In en, this message translates to:
  /// **'Some items fail: see the report'**
  String get reportStatusFail;

  /// No description provided for @reportStatusNotValidated.
  ///
  /// In en, this message translates to:
  /// **'Checked items pass, but some results are NOT VALIDATED'**
  String get reportStatusNotValidated;

  /// No description provided for @reportStatusIncomplete.
  ///
  /// In en, this message translates to:
  /// **'Incomplete: some calculations could not run or are not checked'**
  String get reportStatusIncomplete;

  /// No description provided for @reportFacts.
  ///
  /// In en, this message translates to:
  /// **'{pages} pages · {items} items designed · {fails} failing · largest ratio {ratio}'**
  String reportFacts(int pages, int items, int fails, String ratio);

  /// No description provided for @reportSaveAgain.
  ///
  /// In en, this message translates to:
  /// **'Save PDF again'**
  String get reportSaveAgain;

  /// No description provided for @reportReviewNote.
  ///
  /// In en, this message translates to:
  /// **'Computer output: not checked, approved or stamped by an engineer. The engineer of record must review it before any use for construction.'**
  String get reportReviewNote;

  /// No description provided for @sectionsNextStep.
  ///
  /// In en, this message translates to:
  /// **'{count} members have no section yet'**
  String sectionsNextStep(int count);

  /// No description provided for @sectionsNextStepPreview.
  ///
  /// In en, this message translates to:
  /// **'This is normal after generating the geometry: the templates create the members without sizes. Save to project, then open Sections and materials on the model screen and assign a section and a material to each role (columns, rafters, bracing, struts). Analysis and design need them.'**
  String get sectionsNextStepPreview;

  /// No description provided for @sectionsNextStepModel.
  ///
  /// In en, this message translates to:
  /// **'Assign a section and a material to each role (columns, rafters, bracing, struts) in Sections and materials. Analysis and design need them.'**
  String get sectionsNextStepModel;

  /// No description provided for @assignSectionsNow.
  ///
  /// In en, this message translates to:
  /// **'Assign sections and materials'**
  String get assignSectionsNow;

  /// No description provided for @createProjectFirst.
  ///
  /// In en, this message translates to:
  /// **'Create or open a project first'**
  String get createProjectFirst;

  /// No description provided for @chooseProjectFor.
  ///
  /// In en, this message translates to:
  /// **'{module}: choose a project'**
  String chooseProjectFor(String module);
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
