// Drawings of a project from /api/v1/drawings (Phase 7).
import 'dart:typed_data';

class DrawingInfo {
  DrawingInfo.fromJson(Map<String, dynamic> j)
    : number = j['number'] as String,
      title = j['title'] as String,
      kind = j['kind'] as String,
      available = j['available'] as bool,
      reason = j['reason'] as String? ?? '';

  final String number;
  final String title;

  /// `ga`, `schedule` or `detail`.
  final String kind;
  final bool available;

  /// Why the drawing cannot be produced (empty when available).
  final String reason;
}

/// One exported file: its bytes, the name the server suggests and how many
/// sheets the drawing has.
class DrawingFile {
  DrawingFile({
    required this.bytes,
    required this.fileName,
    required this.sheetCount,
  });

  final Uint8List bytes;
  final String fileName;
  final int sheetCount;
}

const drawingFormats = ['pdf', 'dxf', 'svg', 'png'];

const drawingMime = {
  'pdf': 'application/pdf',
  'dxf': 'image/vnd.dxf',
  'svg': 'image/svg+xml',
  'png': 'image/png',
};
