import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/providers.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/widgets/feedback.dart';
import '../../data/drawings.dart';
import '../../data/models.dart';
import '../../l10n/app_localizations.dart';

/// Phase 7: drawing list, sheet preview and export (PDF, DXF, SVG, PNG).
/// Drawings are produced by the engine from the saved project document.
class DrawingsPage extends ConsumerStatefulWidget {
  const DrawingsPage({super.key, required this.projectId});

  final String projectId;

  @override
  ConsumerState<DrawingsPage> createState() => _DrawingsPageState();
}

class _DrawingsPageState extends ConsumerState<DrawingsPage> {
  String? _loadedFor;
  List<DrawingInfo>? _list;
  String? _error;
  String? _selected;
  int _sheet = 0;
  int _sheetCount = 1;
  Uint8List? _png;
  bool _busy = false;

  Future<void> _loadList(ProjectDocument doc) async {
    _loadedFor = '${doc.id}/${doc.updatedAt.toIso8601String()}';
    try {
      final list = await ref.read(apiClientProvider).listDrawings(doc.json);
      if (!mounted) return;
      setState(() {
        _list = list;
        _error = null;
        final keep = list.any((d) => d.number == _selected && d.available);
        if (!keep) {
          _selected = null;
          _png = null;
        }
      });
      final first = list.where((d) => d.available).firstOrNull;
      if (_selected == null && first != null) await _preview(doc, first.number);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    }
  }

  Future<void> _preview(
    ProjectDocument doc,
    String number, [
    int sheet = 0,
  ]) async {
    setState(() {
      _selected = number;
      _sheet = sheet;
      _busy = true;
      _error = null;
    });
    try {
      final f = await ref
          .read(apiClientProvider)
          .renderDrawing(doc.json, number, 'png', sheet: sheet, dpi: 110);
      if (mounted && _selected == number) {
        setState(() {
          _png = f.bytes;
          _sheetCount = f.sheetCount;
        });
      }
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _export(
    ProjectDocument doc,
    String number,
    String format,
  ) async {
    final t = AppLocalizations.of(context);
    setState(() => _busy = true);
    try {
      final f = await ref
          .read(apiClientProvider)
          .renderDrawing(
            doc.json,
            number,
            format,
            sheet: format == 'pdf' ? 0 : _sheet,
            dpi: 300,
          );
      final saved = await ref.read(fileSaverProvider)(
        f.fileName,
        f.bytes,
        drawingMime[format]!,
      );
      if (saved && mounted) showMessage(context, t.drawingSaved(f.fileName));
    } on ApiException catch (e) {
      if (mounted) showMessage(context, t.errorPrefix(e.message), error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final project = ref.watch(projectProvider(widget.projectId));
    final doc = project.value?.value.document;
    return Scaffold(
      appBar: AppBar(
        title: Text(t.drawings),
        actions: [
          if (doc != null)
            TextButton.icon(
              key: const Key('btn-export-set'),
              onPressed: _busy || !(_list?.any((d) => d.available) ?? false)
                  ? null
                  : () => _export(doc, 'ALL', 'pdf'),
              icon: const Icon(Icons.picture_as_pdf_outlined),
              label: Text(t.drawingExportSet),
            ),
        ],
      ),
      body: project.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text(t.errorPrefix(e.toString()))),
        data: (loaded) {
          final d = loaded.value.document;
          final key = '${d.id}/${d.updatedAt.toIso8601String()}';
          if (_loadedFor != key) {
            WidgetsBinding.instance.addPostFrameCallback((_) => _loadList(d));
            _loadedFor = key;
          }
          return LayoutBuilder(
            builder: (context, box) {
              final wide = box.maxWidth >= 900;
              final list = _listView(t, d);
              final preview = _previewPane(t, d);
              if (wide) {
                return Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SizedBox(width: 340, child: list),
                    const VerticalDivider(width: 1),
                    Expanded(child: preview),
                  ],
                );
              }
              return ListView(
                children: [
                  list,
                  const Divider(height: 1),
                  SizedBox(
                    height: box.maxWidth * 297 / 420 + 150,
                    child: preview,
                  ),
                ],
              );
            },
          );
        },
      ),
    );
  }

  String _kind(AppLocalizations t, String kind) => switch (kind) {
    'ga' => t.drawingsKindGa,
    'schedule' => t.drawingsKindSchedule,
    _ => t.drawingsKindDetail,
  };

  Widget _listView(AppLocalizations t, ProjectDocument doc) {
    final theme = Theme.of(context);
    final list = _list;
    final children = <Widget>[
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
        child: Text(t.drawingsIntro, style: theme.textTheme.bodySmall),
      ),
    ];
    if (list == null) {
      children.add(
        _error != null
            ? Padding(
                padding: const EdgeInsets.all(16),
                child: Text(
                  t.errorPrefix(_error!),
                  style: const TextStyle(color: StatusColors.fail),
                ),
              )
            : const Padding(
                padding: EdgeInsets.all(24),
                child: Center(child: CircularProgressIndicator()),
              ),
      );
    } else {
      String? group;
      for (final d in list) {
        if (d.kind != group) {
          group = d.kind;
          children.add(
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
              child: Text(_kind(t, d.kind), style: theme.textTheme.titleSmall),
            ),
          );
        }
        children.add(
          ListTile(
            key: Key('drawing-${d.number}'),
            dense: true,
            enabled: d.available,
            selected: d.number == _selected,
            leading: Icon(
              d.available ? Icons.description_outlined : Icons.block,
              color: d.available ? null : StatusColors.notImplemented,
            ),
            title: Text('${d.number}  ${d.title}'),
            subtitle: d.available
                ? null
                : Text(
                    '${t.drawingNotAvailable}: ${d.reason}',
                    key: Key('drawing-reason-${d.number}'),
                  ),
            onTap: d.available && !_busy ? () => _preview(doc, d.number) : null,
          ),
        );
      }
    }
    return ListView(shrinkWrap: true, primary: false, children: children);
  }

  Widget _previewPane(AppLocalizations t, ProjectDocument doc) {
    final theme = Theme.of(context);
    final sel = _selected;
    final png = _png;
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(sel ?? t.drawingSelect, style: theme.textTheme.titleMedium),
              if (sel != null && _sheetCount > 1) ...[
                IconButton(
                  key: const Key('sheet-prev'),
                  onPressed: _sheet > 0 && !_busy
                      ? () => _preview(doc, sel, _sheet - 1)
                      : null,
                  icon: const Icon(Icons.chevron_left),
                ),
                Text(t.drawingSheetOf(_sheet + 1, _sheetCount)),
                IconButton(
                  key: const Key('sheet-next'),
                  onPressed: _sheet < _sheetCount - 1 && !_busy
                      ? () => _preview(doc, sel, _sheet + 1)
                      : null,
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
              if (sel != null)
                for (final f in drawingFormats)
                  OutlinedButton.icon(
                    key: Key('btn-export-$f'),
                    onPressed: _busy ? null : () => _export(doc, sel, f),
                    icon: const Icon(Icons.download, size: 18),
                    label: Text(f.toUpperCase()),
                  ),
            ],
          ),
          const SizedBox(height: 8),
          if (_list != null && _error != null)
            Text(
              t.errorPrefix(_error!),
              style: const TextStyle(color: StatusColors.fail),
            ),
          Expanded(
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: Colors.white,
                border: Border.all(color: theme.colorScheme.outlineVariant),
              ),
              child: Stack(
                children: [
                  if (png != null)
                    Positioned.fill(
                      child: InteractiveViewer(
                        key: const Key('drawing-preview'),
                        maxScale: 10,
                        child: Image.memory(png, fit: BoxFit.contain),
                      ),
                    ),
                  if (_busy) const Center(child: CircularProgressIndicator()),
                ],
              ),
            ),
          ),
          const SizedBox(height: 6),
          Text(
            '${t.drawingPreviewZoom} · ${t.drawingsReviewNote}',
            style: theme.textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}
