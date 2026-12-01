import 'package:material_ui/material_ui.dart';

/// Industrial steel-blue palette. Status colours follow the product rule:
/// green = PASS, red = FAIL, orange = WARNING, grey = not implemented.
const _seed = Color(0xFF1F4E79);

class StatusColors {
  static const pass = Color(0xFF2E7D32);
  static const fail = Color(0xFFC62828);
  static const warning = Color(0xFFEF6C00);
  static const notImplemented = Color(0xFF757575);
}

ThemeData buildTheme(Brightness brightness) {
  final scheme = ColorScheme.fromSeed(seedColor: _seed, brightness: brightness);
  return ThemeData(
    colorScheme: scheme,
    useMaterial3: true,
    visualDensity: VisualDensity.standard,
    appBarTheme: AppBarTheme(
      backgroundColor: scheme.surfaceContainer,
      centerTitle: false,
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(10),
        side: BorderSide(color: scheme.outlineVariant),
      ),
    ),
    inputDecorationTheme: const InputDecorationTheme(
      border: OutlineInputBorder(),
    ),
  );
}
