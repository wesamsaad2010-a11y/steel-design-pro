import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Default engine URL. On the Android emulator the host PC is 10.0.2.2.
const defaultServerUrl = 'http://localhost:8000';

class AppSettings {
  const AppSettings({
    this.themeMode = 'system',
    this.languageCode = 'en',
    this.serverUrl = defaultServerUrl,
    this.defaultUnits = 'SI',
  });

  final String themeMode; // system | light | dark
  final String languageCode; // en | ar
  final String serverUrl;
  final String defaultUnits; // SI | US

  Locale get locale => Locale(languageCode);

  AppSettings copyWith({
    String? themeMode,
    String? languageCode,
    String? serverUrl,
    String? defaultUnits,
  }) =>
      AppSettings(
        themeMode: themeMode ?? this.themeMode,
        languageCode: languageCode ?? this.languageCode,
        serverUrl: serverUrl ?? this.serverUrl,
        defaultUnits: defaultUnits ?? this.defaultUnits,
      );
}

final sharedPreferencesProvider =
    Provider<SharedPreferencesAsync>((ref) => SharedPreferencesAsync());

/// Settings loaded before the app starts (see main.dart) so the first frame
/// already has the right theme and language.
final initialSettingsProvider = Provider<AppSettings>((ref) => const AppSettings());

class SettingsController extends Notifier<AppSettings> {
  static const _theme = 'settings.theme';
  static const _lang = 'settings.language';
  static const _url = 'settings.serverUrl';
  static const _units = 'settings.defaultUnits';

  @override
  AppSettings build() => ref.watch(initialSettingsProvider);

  static Future<AppSettings> load(SharedPreferencesAsync prefs) async => AppSettings(
        themeMode: await prefs.getString(_theme) ?? 'system',
        languageCode: await prefs.getString(_lang) ?? 'en',
        serverUrl: await prefs.getString(_url) ?? defaultServerUrl,
        defaultUnits: await prefs.getString(_units) ?? 'SI',
      );

  SharedPreferencesAsync get _prefs => ref.read(sharedPreferencesProvider);

  Future<void> setThemeMode(String value) async {
    state = state.copyWith(themeMode: value);
    await _prefs.setString(_theme, value);
  }

  Future<void> setLanguage(String value) async {
    state = state.copyWith(languageCode: value);
    await _prefs.setString(_lang, value);
  }

  Future<void> setServerUrl(String value) async {
    state = state.copyWith(serverUrl: value.trim());
    await _prefs.setString(_url, value.trim());
  }

  Future<void> setDefaultUnits(String value) async {
    state = state.copyWith(defaultUnits: value);
    await _prefs.setString(_units, value);
  }
}

final settingsProvider =
    NotifierProvider<SettingsController, AppSettings>(SettingsController.new);
