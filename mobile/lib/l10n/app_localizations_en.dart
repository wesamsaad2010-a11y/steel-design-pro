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

  @override
  String andMore(int count) {
    return '…and $count more';
  }

  @override
  String get assignHelp =>
      'Choose a section and a material for each member type. All members of that type get the same assignment. Sections are checked by the engine when you save.';

  @override
  String get assignmentsSaved => 'Sections and materials saved';

  @override
  String get baseFixed => 'Fixed';

  @override
  String get basePinned => 'Pinned';

  @override
  String get calculateProperties => 'Calculate properties';

  @override
  String get choose => 'Choose';

  @override
  String get chooseSection => 'Choose a section';

  @override
  String get coldFormedNote =>
      'Out-to-out dimensions with base-metal thickness t and inside bend radius R. Gross-section properties only; effective widths (AISI S100) are part of member design in Phase 5.';

  @override
  String get dashedUnassigned => 'Dashed: no section yet';

  @override
  String get dimBottomFlangeThickness => 'Bottom flange thickness';

  @override
  String get dimBottomFlangeWidth => 'Bottom flange width';

  @override
  String get dimDepth => 'Depth';

  @override
  String get dimFlangeWidth => 'Flange width';

  @override
  String get dimInsideRadius => 'Inside bend radius R';

  @override
  String get dimLip => 'Lip';

  @override
  String get dimThickness => 'Thickness t';

  @override
  String get dimTopFlangeThickness => 'Top flange thickness';

  @override
  String get dimTopFlangeWidth => 'Top flange width';

  @override
  String get dimWebThickness => 'Web thickness';

  @override
  String get elementFrame => 'Frame element';

  @override
  String get elementTruss => 'Truss element (axial only)';

  @override
  String get fieldBase => 'Column bases';

  @override
  String get fieldBays => 'Number of bays';

  @override
  String get fieldBracingBays => 'Braced bays';

  @override
  String get fieldCantileverLeft => 'Cantilever left';

  @override
  String get fieldCantileverRight => 'Cantilever right';

  @override
  String get fieldColumnHeight => 'Column height';

  @override
  String get fieldDepth => 'Truss depth';

  @override
  String get fieldEaveHeight => 'Eave height';

  @override
  String get fieldLength => 'Building length';

  @override
  String get fieldPanels => 'Number of panels';

  @override
  String get fieldPattern => 'Truss type';

  @override
  String get fieldRidgeHeight => 'Ridge height';

  @override
  String get fieldRoof => 'Roof shape';

  @override
  String get fieldSingleFrame => 'One 2D frame only';

  @override
  String get fieldSlope => 'Roof slope';

  @override
  String get fieldSpan => 'Span';

  @override
  String get fieldSpans => 'Spans across the width';

  @override
  String get fieldWidth => 'Building width';

  @override
  String get generateGeometry => 'Generate geometry';

  @override
  String get generatePreview => 'Generate preview';

  @override
  String get geometrySaved => 'Geometry saved to the project';

  @override
  String get geometryWizard => 'Geometry templates';

  @override
  String get helpBracingBays =>
      'Bay numbers with roof and wall X-bracing, e.g. 1, 8';

  @override
  String get helpRidgeHeight => 'For a mono-slope roof: the high eave';

  @override
  String get helpSlope => 'Rise per run toward +X, e.g. 5 = 5 %';

  @override
  String get helpSpans =>
      'Leave empty for one span, or list widths, e.g. 12, 12';

  @override
  String invalidList(String field) {
    return 'Check the list in “$field”';
  }

  @override
  String get invalidNumber => 'Enter a number';

  @override
  String issueCount(String code, int count) {
    return '$code · $count';
  }

  @override
  String get lengthLabel => 'Length';

  @override
  String get material => 'Material';

  @override
  String get member => 'Member';

  @override
  String memberCount(int count) {
    return '$count members';
  }

  @override
  String get mixed => 'Mixed';

  @override
  String get modelCheck => 'Model check';

  @override
  String get modelCheckOffline => 'The model check needs the engine server.';

  @override
  String get modelCheckPassed => 'No problems found in the model';

  @override
  String modelCheckSummary(int errors, int warnings) {
    return '$errors errors · $warnings warnings';
  }

  @override
  String modelCounts(int nodes, int members, int supports) {
    return '$nodes nodes · $members members · $supports supports';
  }

  @override
  String get mustBePositive => 'Must be greater than zero';

  @override
  String get noGeometry => 'No geometry yet';

  @override
  String get noGeometryHelp =>
      'Generate a frame building, canopy or truss from a template.';

  @override
  String get noSectionSources =>
      'No section sources are available on the engine server.';

  @override
  String get noSectionsFound => 'No sections found';

  @override
  String get nodes => 'Nodes';

  @override
  String get notAssigned => 'Not assigned';

  @override
  String get notImported => 'not imported';

  @override
  String get notValidated => 'NOT VALIDATED';

  @override
  String get plane2d => '2D frame (XZ)';

  @override
  String get plane3d => '3D model';

  @override
  String get preview => 'Preview';

  @override
  String get regenerateGeometry => 'Change geometry';

  @override
  String get replace => 'Replace';

  @override
  String replaceGeometryBody(int count) {
    return 'The project already has $count members. Saving replaces its nodes, members and supports, including their section assignments. Section definitions are kept.';
  }

  @override
  String get replaceGeometryTitle => 'Replace the existing geometry?';

  @override
  String get resetView => 'Reset view';

  @override
  String get roleBeam => 'Beams';

  @override
  String get roleBrace => 'Bracing';

  @override
  String get roleColumn => 'Columns';

  @override
  String get roleEaveStrut => 'Eave struts';

  @override
  String get roleOther => 'Other';

  @override
  String get roleRafter => 'Rafters';

  @override
  String get roleStrut => 'Struts';

  @override
  String get roleTrussChord => 'Truss chords';

  @override
  String get roleTrussWeb => 'Truss web members';

  @override
  String get roofFlat => 'Flat';

  @override
  String get roofGable => 'Gable (two slopes)';

  @override
  String get roofMonoSlope => 'Mono-slope';

  @override
  String get saveToProject => 'Save to project';

  @override
  String get searchSections => 'Search, e.g. W18 or IPE 300';

  @override
  String get section => 'Section';

  @override
  String get sectionFamily => 'Section type';

  @override
  String get sectionsAndMaterials => 'Sections and materials';

  @override
  String get sourceLabel => 'Source';

  @override
  String get structuralModel => 'Structural model';

  @override
  String get sumFrameSpacing => 'Frame spacing';

  @override
  String get sumFrames => 'Frames';

  @override
  String get sumPanelLength => 'Panel length';

  @override
  String get sumRoofSlope => 'Roof slope';

  @override
  String get sumRoofSlopeLeft => 'Left roof slope';

  @override
  String get sumRoofSlopeRight => 'Right roof slope';

  @override
  String get sumSpans => 'Spans';

  @override
  String get templateCanopy => 'Canopy';

  @override
  String get templateFrameBuilding => 'Frame building';

  @override
  String get templateNote =>
      'Templates create nodes, members and supports only. Sections, loads and analysis come next; nothing here is a design result.';

  @override
  String get templateTruss => 'Truss';

  @override
  String get useSection => 'Use this section';

  @override
  String get view3d => '3D view';

  @override
  String get viewFront => 'Front view (XZ)';

  @override
  String get viewHint2d =>
      'Drag to pan · pinch or scroll to zoom · tap a member';

  @override
  String get viewHint3d =>
      'Drag to rotate · two fingers to pan · pinch or scroll to zoom · tap a member';

  @override
  String get viewPlan => 'Plan view (XY)';

  @override
  String get viewSide => 'Side view (YZ)';

  @override
  String get addAreaLoad => 'Dead / live area load';

  @override
  String get addRoofLive => 'Roof live load';

  @override
  String get addSeismic => 'Seismic (ELF)';

  @override
  String get applyReduction => 'Apply the reduction of Section 4.8 (R1, R2)';

  @override
  String get areaLoad => 'Area load';

  @override
  String get areaLoadHelp =>
      'Downward load on the roof, e.g. sheeting and purlins, or collateral';

  @override
  String get combinationsHelp =>
      'Combinations follow ASCE 7-22 Sections 2.3 (LRFD) or 2.4 (ASD), for the project\'s design method. Snow and rain loads are deferred.';

  @override
  String combinationsSaved(int count) {
    return '$count combinations saved';
  }

  @override
  String combinationsTitle(String method) {
    return 'Load combinations ($method)';
  }

  @override
  String get delete => 'Delete';

  @override
  String get deleteLoadCaseBody =>
      'Its loads are removed, and the load combinations must be generated again.';

  @override
  String deleteLoadCaseTitle(String id) {
    return 'Delete load case $id?';
  }

  @override
  String get generateCombinations => 'Generate combinations';

  @override
  String get includeSelfWeight => 'Include member self-weight';

  @override
  String get invalidCaseId => 'Use 1-20 letters, digits or _ . + -';

  @override
  String get liveFactorReduced => 'Use 0.5L in combinations 3a, 4a and 6';

  @override
  String get liveFactorReducedHelp =>
      'ASCE 7-22 2.3.1 Exception 1: only where Lo ≤ 100 psf, not for garages or public assembly';

  @override
  String get loadCaseDeleted => 'Load case deleted';

  @override
  String get loadCaseId => 'Load case name (ID)';

  @override
  String get loadCaseName => 'Description';

  @override
  String get loadCaseNameHelp => 'e.g. Sheeting and purlins, Collateral';

  @override
  String get loadCaseSaved => 'Load case saved';

  @override
  String get loadCases => 'Load cases';

  @override
  String loadCounts(int members, int nodes) {
    return '$members member loads · $nodes nodal loads';
  }

  @override
  String loadDiagram(String id) {
    return 'Loads of case $id';
  }

  @override
  String get loadType => 'Load type (ASCE 7-22 2.2)';

  @override
  String get loads => 'Loads';

  @override
  String loadsCount(int count) {
    return 'Loads ($count)';
  }

  @override
  String get loadsIntro =>
      'Each generator creates load cases from your inputs and records the inputs and code equations used. Values marked NOT VALIDATED still need checking against the standard. Tap the eye to draw a case on the model.';

  @override
  String get loadsNeedGeometry => 'Generate the geometry first.';

  @override
  String get noCombinations => 'No combinations yet';

  @override
  String get noLoadCases => 'No load cases yet';

  @override
  String get perHorizontalArea => 'Per horizontal (plan) area';

  @override
  String get perHorizontalAreaHelp =>
      'Off: per sloped roof area (dead loads). On: per plan area (live, rain).';

  @override
  String get periodEbf =>
      'Steel eccentrically or buckling-restrained braced frame';

  @override
  String get periodMomentFrame => 'Steel moment-resisting frame';

  @override
  String get periodOther => 'All other systems (e.g. concentric bracing)';

  @override
  String get periodType => 'Structure type for Ta (Table 12.8-2)';

  @override
  String get redundancyFactor => 'Redundancy factor ρ (Section 12.3.4)';

  @override
  String get replaceLoadCaseBody =>
      'The existing loads of this case are replaced, and the combinations must be generated again.';

  @override
  String replaceLoadCaseTitle(String id) {
    return 'Replace load case $id?';
  }

  @override
  String get responseFactor => 'Response modification coefficient R';

  @override
  String get responseFactorHelp =>
      'From Table 12.2-1 for your seismic force-resisting system (e.g. 3.5 for steel ordinary moment frames; check the height limits)';

  @override
  String riskCategoryUsed(String cat) {
    return 'Importance factor Ie from the project\'s risk category $cat (Table 1.5-2)';
  }

  @override
  String get roofLiveHelp =>
      'Lo = 20 psf (0.96 kPa), ordinary flat, pitched or curved roofs (Table 4.3-1), applied per plan area.';

  @override
  String get seismicHelp =>
      'Enter SDS, SD1, S1 and TL for the site from the ASCE Hazard Tool or your local code. The software never assumes them. The period uses Ta and Cu (no analysis yet).';

  @override
  String get seismicWeight => 'Effective seismic weight W';

  @override
  String get showOnModel => 'Show on the model';

  @override
  String get tributaryWidth => 'Tributary width';

  @override
  String get tributaryWidthHelp =>
      'Single frame: the spacing to the neighbouring frames';

  @override
  String get typeDead => 'Dead (D)';

  @override
  String get typeLive => 'Live (L)';

  @override
  String get typeRain => 'Rain (R)';

  @override
  String get typeRoofLive => 'Roof live (Lr)';

  @override
  String get typeSeismic => 'Seismic (E)';

  @override
  String get typeSnow => 'Snow (S)';

  @override
  String get typeWind => 'Wind (W)';

  @override
  String get addWind => 'Wind (low-rise, Ch. 28)';

  @override
  String get windHelp =>
      'ASCE 7-22 Chapter 28 envelope procedure for the frames: all basic load cases of Figure 28.3-1 with +GCpi and -GCpi. Enter V and the exposure from your site data (for example SBC 301 or the ASCE Hazard Tool); the app never assumes them.';

  @override
  String windSpeed(String unit) {
    return 'Basic wind speed V ($unit)';
  }

  @override
  String get exposure => 'Exposure category (Section 26.7)';

  @override
  String get enclosure => 'Enclosure classification (Section 26.12)';

  @override
  String get enclosed => 'Enclosed (GCpi ±0.18)';

  @override
  String get partiallyEnclosed => 'Partially enclosed (GCpi ±0.55)';

  @override
  String get partiallyOpen => 'Partially open (GCpi ±0.18)';

  @override
  String get kzt => 'Topographic factor Kzt (Section 26.8)';

  @override
  String get groundElevation =>
      'Ground elevation above sea level (m), optional';

  @override
  String get groundElevationHelp => 'Empty means Ke = 1.0 (Section 26.9)';

  @override
  String get buildingLength => 'Building length';

  @override
  String get endFrame => 'End frame (next to the end wall)';

  @override
  String get includeMinimumWind => 'Add the minimum load of Section 28.3.6';

  @override
  String windCasesSaved(int count) {
    return '$count wind load cases saved';
  }

  @override
  String get replaceWindTitle => 'Replace the wind load cases?';

  @override
  String get replaceWindBody =>
      'The existing wind load cases are replaced, and the load combinations must be generated again.';

  @override
  String get includeMemberSelfWeight => 'Include member self-weight';

  @override
  String get includeMemberSelfWeightHelp =>
      'The analysis adds the weight of every member with a section and material to this dead load case.';

  @override
  String get analysis => 'Analysis';

  @override
  String get analysisIntro =>
      'Linear elastic analysis of the load cases and combinations. Results are calculated on demand and are not saved in the project file.';

  @override
  String get analysisNeedsLoads =>
      'Add load cases (and combinations) before running the analysis.';

  @override
  String get secondOrder => 'Second-order analysis (P-Δ and P-δ)';

  @override
  String get secondOrderHelp =>
      'Solves each combination on its own, so it is slower. The stiffness reductions and notional loads of the AISC Direct Analysis Method are not applied yet (Phase 5).';

  @override
  String get runAnalysis => 'Run analysis';

  @override
  String get analysisRunning => 'Running the analysis…';

  @override
  String get resultSet => 'Result set';

  @override
  String get combinationsGroup => 'Combination';

  @override
  String get caseGroup => 'Load case';

  @override
  String get modeDeformed => 'Deformed';

  @override
  String maxDisplacementAt(String value, int node) {
    return 'Max. displacement $value at node $node';
  }

  @override
  String equilibriumOk(String ratio) {
    return 'Equilibrium check passed (residual $ratio)';
  }

  @override
  String equilibriumFailed(String ratio) {
    return 'Equilibrium check FAILED (residual $ratio)';
  }

  @override
  String secondOrderInfo(int iterations, String amp) {
    return 'Second-order: $iterations iterations, displacement amplification $amp';
  }

  @override
  String get reactions => 'Reactions';

  @override
  String get node => 'Node';

  @override
  String memberValues(int id) {
    return 'Member $id: internal forces';
  }

  @override
  String get tapMemberForValues =>
      'Tap a member on the model to see its internal forces.';

  @override
  String get resultSigns =>
      'N > 0 is tension. Forces are in member local axes; moment diagrams are drawn on the tension side. The deformed shape is exaggerated.';

  @override
  String stationX(String unit) {
    return 'x ($unit)';
  }

  @override
  String resultsUseUnvalidated(String cases) {
    return 'Some load cases used here are NOT VALIDATED, so these results are NOT VALIDATED either: $cases';
  }

  @override
  String get design => 'Design';

  @override
  String get designIntro =>
      'Member design to AISC 360-22 by the Direct Analysis Method: every combination is analysed second-order with reduced stiffness and notional loads, and every member is checked at every result station.';

  @override
  String designNeedsCombos(String method) {
    return 'Generate the $method load combinations first (Loads page).';
  }

  @override
  String get designLengths => 'Buckling and unbraced lengths';

  @override
  String get designLengthsHelp =>
      'Leave a field empty to use the member length. K = 1 under the Direct Analysis Method. Lateral braces are taken as equally spaced.';

  @override
  String lcMajor(String unit) {
    return 'Lc about x-x, in-plane ($unit)';
  }

  @override
  String lcMinor(String unit) {
    return 'Lc about y-y, out-of-plane ($unit)';
  }

  @override
  String lbPos(String unit) {
    return 'Lb, flange on local +z: top of beams and rafters ($unit)';
  }

  @override
  String lbNeg(String unit) {
    return 'Lb, flange on local −z: bottom of beams and rafters ($unit)';
  }

  @override
  String get memberLength => 'member length';

  @override
  String get serviceabilityLimits => 'Serviceability limits (project criteria)';

  @override
  String get serviceabilityHelp =>
      'AISC 360-22 and ASCE 7-22 give no numerical limits for these checks: enter your project\'s criteria.';

  @override
  String get verticalRatio => 'Vertical deflection under L, Lr, S: length / ';

  @override
  String get driftRatio => 'Column drift under W: height / ';

  @override
  String get windFactor => 'Factor on W cases for drift';

  @override
  String get runDesign => 'Run design';

  @override
  String get designRunning =>
      'Analysing every combination and checking the members…';

  @override
  String designSummary(int pass, int fail, int other) {
    return '$pass pass · $fail fail · $other not checked';
  }

  @override
  String get checkTension => 'Tension';

  @override
  String get checkCompression => 'Compression';

  @override
  String get checkFlexureMajor => 'Flexure x-x';

  @override
  String get checkFlexureMinor => 'Flexure y-y';

  @override
  String get checkShearMajor => 'Shear, web';

  @override
  String get checkShearMinor => 'Shear, flanges';

  @override
  String get checkCombined => 'Axial + flexure';

  @override
  String get statusPass => 'PASS';

  @override
  String get statusFail => 'FAIL';

  @override
  String get statusNotChecked => 'NOT CHECKED';

  @override
  String get statusError => 'ERROR';

  @override
  String checkAt(String combination, String x) {
    return '$combination, x = $x';
  }

  @override
  String get serviceability => 'Serviceability';

  @override
  String get deflectionVertical => 'Vertical';

  @override
  String get deflectionDrift => 'Drift';

  @override
  String get designLegend =>
      'Green ≤ 0.9 · orange 0.9–1.0 · red > 1.0 or error · grey not checked';

  @override
  String designRuns(int count) {
    return '$count second-order analyses';
  }

  @override
  String get designLengthsSaved => 'Design lengths saved';

  @override
  String get purlins => 'Purlins and girts';

  @override
  String get purlinsSubtitle => 'Cold-formed C and Z sections, AISI S100-16';

  @override
  String get purlinsIntro =>
      'Simple-span design of a cold-formed roof purlin or wall girt to AISI S100-16 (2020) by the Direct Strength Method. Local and distortional buckling are found by the finite strip method. Site wind values are entered by you.';

  @override
  String get purlinRoof => 'Roof purlin';

  @override
  String get purlinWall => 'Wall girt';

  @override
  String get cfLippedC => 'Lipped C';

  @override
  String get cfLippedZ => 'Lipped Z';

  @override
  String get cfDepth => 'Depth D';

  @override
  String get cfFlange => 'Flange width B';

  @override
  String get cfLip => 'Lip';

  @override
  String get cfThickness => 'Thickness t';

  @override
  String get cfRadius => 'Inner bend radius R';

  @override
  String get purlinSpacing => 'Spacing (tributary width)';

  @override
  String get bridgingLines => 'Bridging lines per span';

  @override
  String get loadsUnfactored => 'Loads (unfactored, on the cladding surface)';

  @override
  String get deadCladding =>
      'Dead load: cladding and services, without self-weight';

  @override
  String get roofLive => 'Roof live load Lr';

  @override
  String get windToward => 'Wind toward the cladding (0 or more)';

  @override
  String get windAway => 'Wind away from the cladding (0 or less)';

  @override
  String get windCcHelper => 'Wind pressures from ASCE 7-22 Chapter 30';

  @override
  String get windCcHelp =>
      'Components and cladding, Part 1 (h up to 18.3 m). The effective wind area is the span times the larger of the spacing and span / 3. Pick the zone the member is in to fill both wind pressures.';

  @override
  String get calculatePressures => 'Calculate pressures';

  @override
  String windZone(String zone) {
    return 'Zone $zone';
  }

  @override
  String get rMethod => 'Uplift by the R method (Section I6.2.1)';

  @override
  String get rMethodHelp =>
      'Use only when the through-fastened panel and fastener conditions of Section I6.2.1 are met. Otherwise uplift is checked for lateral-torsional buckling between bridging lines.';

  @override
  String get insulationThickness => 'Insulation thickness';

  @override
  String get deflectionLimitLive => 'Deflection limit under Lr: span /';

  @override
  String get deflectionLimitWind => 'Deflection limit under wind: span /';

  @override
  String get purlinSaved => 'Purlin inputs saved';

  @override
  String get checkSection => 'Check section';

  @override
  String get purlinScope =>
      'Not covered: continuous or lapped spans, web crippling at the supports (G5), wind on roofs steeper than 27°, and the rotational restraint of the sheeting.';

  @override
  String get checkFlexureIn => 'Bending, load toward the cladding';

  @override
  String get checkFlexureOut => 'Bending, load away from the cladding';

  @override
  String get checkShear => 'Shear';

  @override
  String get checkBendingShear => 'Bending and shear';

  @override
  String get checkDeflection => 'Deflection';

  @override
  String get elasticBuckling => 'Elastic buckling (finite strip method)';

  @override
  String get statusNotApplicable => 'NOT APPLICABLE';

  @override
  String get notesTitle => 'Notes';

  @override
  String get mustBeNonNegative => 'Must be 0 or more';

  @override
  String get mustBeNonPositive => 'Must be 0 or less';

  @override
  String get roofAngle => 'Roof angle (°)';

  @override
  String get windDeflectionFactor => 'Factor on wind for deflection (0 to 1)';

  @override
  String get mustBeAtMostOne => 'Must be 1 or less';

  @override
  String get connections => 'Connections';

  @override
  String get connectionsSubtitle =>
      'Shear tab, brace gusset, base plate and end plate';

  @override
  String get connectionsIntro =>
      'Connection design to AISC 360-22 Chapter J, AISC Design Guides 1 and 4 and ACI 318-19 Chapter 17. Enter the required forces from the analysis (factored for LRFD, service-level combinations for ASD). A limit state that is not implemented is listed as NOT IMPLEMENTED and the connection is marked INCOMPLETE.';

  @override
  String get connShearTab => 'Shear tab';

  @override
  String get connGusset => 'Brace gusset';

  @override
  String get connBasePlate => 'Base plate';

  @override
  String get connForces => 'Required forces';

  @override
  String get connBolts => 'Bolts';

  @override
  String get connPlates => 'Plates and members';

  @override
  String get connWelds => 'Welds';

  @override
  String get connConcrete => 'Concrete support';

  @override
  String get connRods => 'Anchor rods';

  @override
  String get basePlateScope =>
      'Pinned base of an I-section column (axial force and shear, no moment). Rods in two lines, one on each side of the web. Anchorage in concrete (ACI 318-19 Chapter 17) uses factored loads, so it is checked with LRFD only.';

  @override
  String get checkConnection => 'Check connection';

  @override
  String get connectionSaved => 'Connection inputs saved';

  @override
  String get statusIncomplete => 'INCOMPLETE';

  @override
  String get cfShear => 'Shear V';

  @override
  String get cfTension => 'Tension';

  @override
  String get cfCompression => 'Compression';

  @override
  String get cfBolt => 'Bolt size';

  @override
  String get cfBoltGroup => 'Bolt group (Table J3.2)';

  @override
  String get cfThreadsExcluded => 'Threads excluded from the shear planes';

  @override
  String get cfBoltsInLine => 'Number of bolts';

  @override
  String get cfPitch => 'Bolt spacing';

  @override
  String get cfGauge => 'Spacing between bolt lines';

  @override
  String get cfLines => 'Bolt lines across the force';

  @override
  String get cfBoltsPerLine => 'Bolts per line';

  @override
  String get cfShearPlanes => 'Shear planes';

  @override
  String get cfSlipCritical => 'Slip-critical (J3.9)';

  @override
  String get cfSurface => 'Faying surface class';

  @override
  String get cfDeformation =>
      'Hole deformation at service load is a design consideration';

  @override
  String get cfPlateThickness => 'Plate thickness';

  @override
  String get cfPlateMaterial => 'Plate material';

  @override
  String get cfEdgeVertical => 'Plate top and bottom edge distance';

  @override
  String get cfEdgePlate => 'Plate edge beyond the bolt line';

  @override
  String get cfWeldToBolts => 'Weld line to bolt line, a';

  @override
  String get cfBeamWeb => 'Beam web thickness tw';

  @override
  String get cfBeamMaterial => 'Beam material';

  @override
  String get cfEdgeBeam => 'Beam end to bolt line';

  @override
  String get cfSupportThickness => 'Thickness of the support';

  @override
  String get cfGussetThickness => 'Gusset thickness';

  @override
  String get cfGussetMaterial => 'Gusset material';

  @override
  String get cfEdgeEnd => 'Gusset end distance';

  @override
  String get cfEdgeSide => 'Side edge distance (one line)';

  @override
  String get cfUnbracedLength => 'Gusset unbraced length L';

  @override
  String get cfKFactor => 'Effective length factor K';

  @override
  String get cfBraceThickness => 'Brace connected element thickness';

  @override
  String get cfBraceMaterial => 'Brace material';

  @override
  String get cfBraceEdgeEnd => 'Brace end distance';

  @override
  String get cfWeld => 'Fillet weld size';

  @override
  String get cfWeldLength => 'Weld length each side';

  @override
  String get cfWeldAngle => 'Angle between force and weld (°)';

  @override
  String get cfFexx => 'Electrode strength FEXX';

  @override
  String get cfPlateB => 'Plate width B';

  @override
  String get cfPlateN => 'Plate length N';

  @override
  String get cfPedestalB => 'Concrete support width';

  @override
  String get cfPedestalN => 'Concrete support length';

  @override
  String get cfFc => 'Concrete strength f\'c';

  @override
  String get cfRods => 'Number of anchor rods';

  @override
  String get cfRodDiameter => 'Rod diameter';

  @override
  String get cfRodGrade => 'Rod grade';

  @override
  String get cfShearByRods => 'Shear taken by the anchor rods';

  @override
  String get ccBolts => 'Bolts: shear, bearing and tearout';

  @override
  String get ccSlip => 'Slip resistance';

  @override
  String get ccPlateShearYielding => 'Plate shear yielding';

  @override
  String get ccPlateShearRupture => 'Plate shear rupture';

  @override
  String get ccBlockShear => 'Block shear';

  @override
  String get ccBraceBlockShear => 'Block shear of the brace';

  @override
  String get ccPlateFlexYielding =>
      'Plate flexure (yielding or lateral-torsional buckling)';

  @override
  String get ccPlateFlexRupture => 'Plate flexural rupture';

  @override
  String get ccTensionYielding => 'Gusset tensile yielding (Whitmore)';

  @override
  String get ccTensionRupture => 'Gusset tensile rupture (Whitmore)';

  @override
  String get ccCompression => 'Gusset compression';

  @override
  String get ccWeld => 'Weld';

  @override
  String get ccConcreteBearing => 'Concrete bearing';

  @override
  String get ccRodTension => 'Anchor rod tension';

  @override
  String get ccRodShear => 'Anchor rod shear';

  @override
  String get ccRodCombined => 'Anchor rod tension with shear';

  @override
  String get endPlateScope =>
      'Extended end plate (AISC Design Guide 4, thick plate): rafter to column flange (knee) or rafter to rafter (splice). Moment and shear only; axial force in the rafter is not included.';

  @override
  String get connEndPlate => 'End plate';

  @override
  String get connBeam => 'Beam (rafter)';

  @override
  String get connColumn => 'Column';

  @override
  String get cfConfiguration => 'Configuration (4E, 4ES, 8ES)';

  @override
  String get cfMoment => 'Moment at the column face';

  @override
  String get cfBeamDepth => 'Beam depth d';

  @override
  String get cfBeamFlangeWidth => 'Beam flange width bf';

  @override
  String get cfBeamFlangeThickness => 'Beam flange thickness tf';

  @override
  String get cfEndPlateWidth => 'End plate width bp';

  @override
  String get cfPfOuter => 'Flange to outer bolt row pfo';

  @override
  String get cfPfInner => 'Flange to inner bolt row pfi';

  @override
  String get cfEdgeDe => 'Outer bolt row to plate edge de';

  @override
  String get cfPb => 'Spacing of bolt rows pb (8ES)';

  @override
  String get cfStiffenerThickness => 'End plate stiffener thickness (4ES, 8ES)';

  @override
  String get cfStiffenerMaterial => 'Stiffener material';

  @override
  String get cfFlangeWeld => 'Flange fillet weld (0 = full penetration)';

  @override
  String get cfWebWeld => 'Web fillet weld (both sides)';

  @override
  String get cfSplice => 'Splice to an identical end plate (no column)';

  @override
  String get cfColumnDepth => 'Column depth dc';

  @override
  String get cfColumnFlangeWidth => 'Column flange width bfc';

  @override
  String get cfColumnFlangeThickness => 'Column flange thickness tfc';

  @override
  String get cfColumnWeb => 'Column web thickness twc';

  @override
  String get cfColumnK => 'Column kc (flange face to web fillet / weld toe)';

  @override
  String get cfColumnMaterial => 'Column material';

  @override
  String get cfColumnStiffened => 'Column stiffeners (continuity plates)';

  @override
  String get cfColumnStiffenerThickness => 'Column stiffener thickness';

  @override
  String get cfNearColumnTop => 'Beam flange closer than dc to the column top';

  @override
  String get cfColumnAxial => 'Column axial force';

  @override
  String get cfColDepth => 'Column depth d';

  @override
  String get cfColFlangeWidth => 'Column flange width bf';

  @override
  String get cfColWeb => 'Column web thickness tw';

  @override
  String get cfRodGauge => 'Rod gauge across the web';

  @override
  String get cfRodPitch => 'Rod spacing along the web';

  @override
  String get cfEmbedment => 'Effective embedment hef';

  @override
  String get cfBearingArea => 'Net bearing area of nut / head Abrg';

  @override
  String get cfCracked => 'Cracked concrete at service loads';

  @override
  String get cfSupplementary => 'Supplementary reinforcement present';

  @override
  String get cfGroutPad => 'Built-up grout pad';

  @override
  String get cfConcreteDepth => 'Concrete depth ha';

  @override
  String get cfShearAlongN => 'Shear along the plate length N';

  @override
  String get ccBoltRupture => 'Bolt rupture without prying';

  @override
  String get ccEndPlateYielding => 'End plate yielding (thick plate)';

  @override
  String get ccExtShearYielding => 'Extension shear yielding';

  @override
  String get ccExtShearRupture => 'Extension shear rupture';

  @override
  String get ccStiffenerThickness => 'Stiffener thickness';

  @override
  String get ccStiffenerBuckling => 'Stiffener local buckling';

  @override
  String get ccBoltShear => 'Compression bolts in shear';

  @override
  String get ccPlateBearing => 'Bolt bearing on the end plate';

  @override
  String get ccColumnFlangeBearing => 'Bolt bearing on the column flange';

  @override
  String get ccFlangeWeld => 'Flange weld';

  @override
  String get ccWebWeldTension => 'Web weld near the tension bolts';

  @override
  String get ccWebWeldShear => 'Web weld in shear';

  @override
  String get ccColumnFlangeYielding => 'Column flange yielding';

  @override
  String get ccColumnWebYielding => 'Column web local yielding';

  @override
  String get ccColumnWebBuckling => 'Column web buckling';

  @override
  String get ccColumnWebCrippling => 'Column web crippling';

  @override
  String get ccPanelZone => 'Panel zone shear';

  @override
  String get ccPlateBendingCompression => 'Base plate bending (bearing)';

  @override
  String get ccPlateBendingUplift => 'Base plate bending (uplift)';

  @override
  String get ccAnchorSteelTension => 'Anchor steel in tension (ACI)';

  @override
  String get ccAnchorBreakoutTension => 'Concrete breakout in tension';

  @override
  String get ccAnchorPullout => 'Anchor pullout';

  @override
  String get ccAnchorSideBlowout => 'Side-face blowout';

  @override
  String get ccAnchorSteelShear => 'Anchor steel in shear (ACI)';

  @override
  String get ccAnchorBreakoutShear => 'Concrete breakout in shear';

  @override
  String get ccAnchorPryout => 'Concrete pryout';

  @override
  String get ccAnchorInteraction => 'Tension and shear interaction (ACI 17.8)';

  @override
  String get drawingsSubtitle =>
      'GA drawings, schedules and connection details: PDF, DXF, SVG, PNG';

  @override
  String get drawingsIntro =>
      'Drawings are generated from the saved project. Save your changes before you preview or export.';

  @override
  String get drawingsKindGa => 'General arrangement';

  @override
  String get drawingsKindSchedule => 'Schedules';

  @override
  String get drawingsKindDetail => 'Connection details';

  @override
  String get drawingNotAvailable => 'Not available';

  @override
  String drawingSheetOf(int n, int count) {
    return 'Sheet $n of $count';
  }

  @override
  String get drawingExportSet => 'Export full set (PDF)';

  @override
  String drawingSaved(String name) {
    return 'Saved $name';
  }

  @override
  String get drawingSelect => 'Select a drawing to preview it';

  @override
  String get drawingPreviewZoom => 'Pinch or scroll to zoom';

  @override
  String get drawingsReviewNote =>
      'For review only: not for construction until checked and approved by the engineer of record.';

  @override
  String get reportsSubtitle =>
      'Calculation report (PDF) with every result traceable to its combination and clause';

  @override
  String get reportIntro =>
      'The report is generated from the saved project. The engine runs the analysis and the member, purlin and connection designs again, so save your changes first. Large 3D models take a few seconds.';

  @override
  String get reportContents => 'Contents';

  @override
  String get reportContentsList =>
      'Cover and contents, project information, codes, assumptions, geometry, materials, sections, loads (wind, snow, seismic), combinations, analysis method, reactions, displacements, force diagrams (N, V, M, T), member design with governing checks, purlins and girts, connections, demand/capacity ratios, deflection checks, drawings, limitations and final summary.';

  @override
  String get reportIncludeDrawings => 'Attach the drawings';

  @override
  String get reportIncludeDrawingsHelp =>
      'Adds the available drawing sheets as A3 pages at the end';

  @override
  String get reportGenerate => 'Generate report (PDF)';

  @override
  String get reportGenerating => 'Generating...';

  @override
  String get reportStatusPass => 'All checked items pass';

  @override
  String get reportStatusFail => 'Some items fail: see the report';

  @override
  String get reportStatusNotValidated =>
      'Checked items pass, but some results are NOT VALIDATED';

  @override
  String get reportStatusIncomplete =>
      'Incomplete: some calculations could not run or are not checked';

  @override
  String reportFacts(int pages, int items, int fails, String ratio) {
    return '$pages pages · $items items designed · $fails failing · largest ratio $ratio';
  }

  @override
  String get reportSaveAgain => 'Save PDF again';

  @override
  String get reportReviewNote =>
      'Computer output: not checked, approved or stamped by an engineer. The engineer of record must review it before any use for construction.';

  @override
  String sectionsNextStep(int count) {
    return '$count members have no section yet';
  }

  @override
  String get sectionsNextStepPreview =>
      'This is normal after generating the geometry: the templates create the members without sizes. Save to project, then open Sections and materials on the model screen and assign a section and a material to each role (columns, rafters, bracing, struts). Analysis and design need them.';

  @override
  String get sectionsNextStepModel =>
      'Assign a section and a material to each role (columns, rafters, bracing, struts) in Sections and materials. Analysis and design need them.';

  @override
  String get assignSectionsNow => 'Assign sections and materials';

  @override
  String get createProjectFirst => 'Create or open a project first';

  @override
  String chooseProjectFor(String module) {
    return '$module: choose a project';
  }
}
