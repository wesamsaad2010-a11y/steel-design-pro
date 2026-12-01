import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/settings.dart';
import '../../core/widgets/engine_status.dart';
import '../../l10n/app_localizations.dart';

class SettingsPage extends ConsumerStatefulWidget {
  const SettingsPage({super.key});

  @override
  ConsumerState<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends ConsumerState<SettingsPage> {
  late final _url = TextEditingController(
    text: ref.read(settingsProvider).serverUrl,
  );

  @override
  void dispose() {
    _url.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final s = ref.watch(settingsProvider);
    final c = ref.read(settingsProvider.notifier);
    return Scaffold(
      appBar: AppBar(title: Text(t.settings)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(t.theme, style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(height: 4),
          SegmentedButton<String>(
            segments: [
              ButtonSegment(value: 'system', label: Text(t.themeSystem)),
              ButtonSegment(value: 'light', label: Text(t.themeLight)),
              ButtonSegment(value: 'dark', label: Text(t.themeDark)),
            ],
            selected: {s.themeMode},
            onSelectionChanged: (v) => c.setThemeMode(v.first),
          ),
          const SizedBox(height: 16),
          Text(t.language, style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(height: 4),
          SegmentedButton<String>(
            key: const Key('language'),
            segments: const [
              ButtonSegment(value: 'en', label: Text('English')),
              ButtonSegment(value: 'ar', label: Text('العربية')),
            ],
            selected: {s.languageCode},
            onSelectionChanged: (v) => c.setLanguage(v.first),
          ),
          const SizedBox(height: 16),
          Text(t.defaultUnits, style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(height: 4),
          SegmentedButton<String>(
            segments: [
              ButtonSegment(value: 'SI', label: Text(t.unitsSI)),
              ButtonSegment(value: 'US', label: Text(t.unitsUS)),
            ],
            selected: {s.defaultUnits},
            onSelectionChanged: (v) => c.setDefaultUnits(v.first),
          ),
          const SizedBox(height: 24),
          TextField(
            controller: _url,
            keyboardType: TextInputType.url,
            textDirection: TextDirection.ltr,
            decoration: InputDecoration(
              labelText: t.serverUrl,
              helperText: t.serverUrlHelp,
              suffixIcon: IconButton(
                icon: const Icon(Icons.check),
                tooltip: t.save,
                onPressed: () async {
                  await c.setServerUrl(_url.text);
                  ref.invalidate(engineHealthProvider);
                  ref.invalidate(projectListProvider);
                },
              ),
            ),
          ),
          const SizedBox(height: 16),
          const EngineStatusCard(),
          const SizedBox(height: 24),
          Text(t.about, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          Text(t.disclaimer),
        ],
      ),
    );
  }
}
