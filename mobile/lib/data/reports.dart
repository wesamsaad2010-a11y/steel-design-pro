// Structural calculation report from /api/v1/reports (Phase 8).
import 'dart:typed_data';

/// The report PDF and the summary the server sends with it.
class ReportFile {
  ReportFile({
    required this.bytes,
    required this.fileName,
    required this.pages,
    required this.status,
    required this.items,
    required this.fails,
    required this.maxRatio,
  });

  final Uint8List bytes;
  final String fileName;
  final int pages;

  /// PASS, FAIL, NOT_VALIDATED or INCOMPLETE.
  final String status;

  /// Designed items (members, deflection checks, purlins, connections).
  final int items;
  final int fails;
  final double? maxRatio;
}
