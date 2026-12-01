import 'package:file_picker/file_picker.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../core/api_client.dart';
import '../../core/widgets/feedback.dart';
import '../../l10n/app_localizations.dart';

void _refreshLists(WidgetRef ref) => ref.invalidate(projectListProvider);

Future<void> importProjectFlow(BuildContext context, WidgetRef ref) async {
  final t = AppLocalizations.of(context);
  final files = await FilePicker.pickFiles(
    type: FileType.custom,
    allowedExtensions: const ['json'],
  );
  if (files.isEmpty || !context.mounted) return;
  try {
    final bytes = await files.first.xFile.readAsBytes();
    final env = await ref.read(projectRepositoryProvider).import(bytes);
    _refreshLists(ref);
    if (!context.mounted) return;
    showMessage(
      context,
      env.migrationsApplied.isEmpty
          ? t.projectImported
          : '${t.projectImported}. ${t.migrated(env.migrationsApplied.join(', '))}',
    );
    context.go('/projects/${env.document.id}');
  } on ApiException catch (e) {
    if (context.mounted) {
      showMessage(context, t.errorPrefix(e.message), error: true);
    }
  }
}

Future<void> exportProjectFlow(
  BuildContext context,
  WidgetRef ref,
  String id,
  String name,
) async {
  final t = AppLocalizations.of(context);
  try {
    final bytes = await ref.read(projectRepositoryProvider).export(id);
    final safe = name.replaceAll(RegExp(r'[^\w\-]+'), '_');
    final saved = await FilePicker.saveFile(
      fileName: '$safe.sdp.json',
      bytes: bytes,
      mimeType: 'application/json',
    );
    if (saved != null && context.mounted) {
      showMessage(context, t.projectExported);
    }
  } on ApiException catch (e) {
    if (context.mounted) {
      showMessage(context, t.errorPrefix(e.message), error: true);
    }
  }
}

Future<void> duplicateProjectFlow(
  BuildContext context,
  WidgetRef ref,
  String id,
) async {
  final t = AppLocalizations.of(context);
  try {
    final env = await ref.read(projectRepositoryProvider).duplicate(id);
    _refreshLists(ref);
    if (!context.mounted) return;
    showMessage(context, t.projectDuplicated);
    context.go('/projects/${env.document.id}');
  } on ApiException catch (e) {
    if (context.mounted) {
      showMessage(context, t.errorPrefix(e.message), error: true);
    }
  }
}

Future<void> archiveProjectFlow(
  BuildContext context,
  WidgetRef ref,
  String id,
  bool archive,
) async {
  final t = AppLocalizations.of(context);
  try {
    await ref.read(projectRepositoryProvider).setArchived(id, archive);
    _refreshLists(ref);
    ref.invalidate(projectProvider(id));
    if (context.mounted) {
      showMessage(context, archive ? t.projectArchived : t.projectRestored);
    }
  } on ApiException catch (e) {
    if (context.mounted) {
      showMessage(context, t.errorPrefix(e.message), error: true);
    }
  }
}
