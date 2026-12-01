import 'dart:math' as math;
import 'dart:ui';

import '../../data/structural.dart';

/// Orthographic view of the model. Engine axes: X across the width, Y along
/// the length, Z up. [yaw] turns about Z; [pitch] tilts the view down
/// (positive = looking from above). yaw = pitch = 0 is the front (XZ) view.
class ViewProjection {
  const ViewProjection({
    this.yaw = 0,
    this.pitch = 0,
    this.zoom = 1,
    this.pan = Offset.zero,
  });

  final double yaw;
  final double pitch;
  final double zoom;
  final Offset pan;

  static const iso = ViewProjection(yaw: -math.pi / 6, pitch: math.pi / 7);
  static const front = ViewProjection();
  static const side = ViewProjection(yaw: -math.pi / 2);
  static const plan = ViewProjection(pitch: math.pi / 2);

  ViewProjection copyWith({
    double? yaw,
    double? pitch,
    double? zoom,
    Offset? pan,
  }) => ViewProjection(
    yaw: yaw ?? this.yaw,
    pitch: (pitch ?? this.pitch).clamp(-math.pi / 2, math.pi / 2),
    zoom: (zoom ?? this.zoom).clamp(0.2, 50.0),
    pan: pan ?? this.pan,
  );

  /// Model point (mm) to view-plane coordinates (mm, v up) before fitting.
  Offset rotate(double x, double y, double z) {
    final c = math.cos(yaw), s = math.sin(yaw);
    final x1 = x * c - y * s;
    final y1 = x * s + y * c;
    final v = z * math.cos(pitch) + y1 * math.sin(pitch);
    return Offset(x1, v);
  }
}

/// A projection fitted to a canvas: maps model points to screen pixels.
class FittedView {
  FittedView(this.model, this.view, Size size) {
    final pts = {for (final n in model.nodes) n.id: view.rotate(n.x, n.y, n.z)};
    if (pts.isEmpty) {
      _scale = 1;
      _origin = Offset(size.width / 2, size.height / 2);
      _centre = Offset.zero;
      _points = const {};
      return;
    }
    var minX = double.infinity, maxX = -double.infinity;
    var minY = double.infinity, maxY = -double.infinity;
    for (final p in pts.values) {
      minX = math.min(minX, p.dx);
      maxX = math.max(maxX, p.dx);
      minY = math.min(minY, p.dy);
      maxY = math.max(maxY, p.dy);
    }
    const margin = 32.0;
    final w = math.max(maxX - minX, 1.0), h = math.max(maxY - minY, 1.0);
    final fit = math.min(
      math.max(size.width - 2 * margin, 1) / w,
      math.max(size.height - 2 * margin, 1) / h,
    );
    _scale = fit * view.zoom;
    _centre = Offset((minX + maxX) / 2, (minY + maxY) / 2);
    _origin = Offset(size.width / 2, size.height / 2) + view.pan;
    _points = {for (final e in pts.entries) e.key: _toScreen(e.value)};
  }

  Offset _toScreen(Offset v) =>
      _origin + Offset(v.dx - _centre.dx, -(v.dy - _centre.dy)) * _scale;

  /// Any model point (mm) to screen pixels.
  Offset project(double x, double y, double z) =>
      _toScreen(view.rotate(x, y, z));

  final StructuralModel model;
  final ViewProjection view;
  late final double _scale;
  late final Offset _origin;
  late final Offset _centre;
  late final Map<int, Offset> _points;

  Offset? node(int id) => _points[id];

  /// Member closest to [p] within [tolerance] pixels, or null.
  ModelMember? pick(Offset p, {double tolerance = 14}) {
    ModelMember? best;
    var bestD = tolerance;
    for (final m in model.members) {
      final a = _points[m.nodeI], b = _points[m.nodeJ];
      if (a == null || b == null) continue;
      final d = distanceToSegment(p, a, b);
      if (d <= bestD) {
        bestD = d;
        best = m;
      }
    }
    return best;
  }
}

double distanceToSegment(Offset p, Offset a, Offset b) {
  final ab = b - a;
  final len2 = ab.dx * ab.dx + ab.dy * ab.dy;
  if (len2 == 0) return (p - a).distance;
  final t = (((p - a).dx * ab.dx + (p - a).dy * ab.dy) / len2).clamp(0.0, 1.0);
  return (p - (a + ab * t)).distance;
}

/// Member length in mm.
double memberLength(StructuralModel model, ModelMember m) {
  ModelNode? find(int id) {
    for (final n in model.nodes) {
      if (n.id == id) return n;
    }
    return null;
  }

  final a = find(m.nodeI), b = find(m.nodeJ);
  if (a == null || b == null) return 0;
  final dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z;
  return math.sqrt(dx * dx + dy * dy + dz * dz);
}
