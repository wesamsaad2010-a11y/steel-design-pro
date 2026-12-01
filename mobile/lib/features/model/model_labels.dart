import '../../l10n/app_localizations.dart';

String roleLabel(AppLocalizations t, String role) => switch (role) {
  'column' => t.roleColumn,
  'rafter' => t.roleRafter,
  'beam' => t.roleBeam,
  'truss_chord' => t.roleTrussChord,
  'truss_web' => t.roleTrussWeb,
  'brace' => t.roleBrace,
  'eave_strut' => t.roleEaveStrut,
  'strut' => t.roleStrut,
  _ => t.roleOther,
};

String templateLabel(AppLocalizations t, String name) => switch (name) {
  'frame-building' || 'frame_building' => t.templateFrameBuilding,
  'canopy' => t.templateCanopy,
  'truss' => t.templateTruss,
  _ => name,
};
