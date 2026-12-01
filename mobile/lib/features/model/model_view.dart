import 'dart:math' as math;

import 'package:flutter/gestures.dart';
import 'package:material_ui/material_ui.dart';

import '../../data/structural.dart';
import '../../l10n/app_localizations.dart';
import 'model_labels.dart';
import 'view_projection.dart';

const roleColors = <String, Color>{
  'column': Color(0xFF1565C0),
  'rafter': Color(0xFF2E7D32),
  'beam': Color(0xFF00838F),
  'truss_chord': Color(0xFF6A1B9A),
  'truss_web': Color(0xFFAD1457),
  'brace': Color(0xFFEF6C00),
  'eave_strut': Color(0xFF5D4037),
  'strut': Color(0xFF795548),
  'other': Color(0xFF616161),
};

/// Interactive 2D/3D wireframe of the structural model.
///
/// One finger (or mouse drag) rotates a 3D model and pans a 2D one; pinch or
/// the mouse wheel zooms; two fingers pan. Tapping a member selects it.
class ModelView extends StatefulWidget {
  const ModelView({
    super.key,
    required this.model,
    this.selected,
    this.onSelect,
    this.height = 360,
  });

  final StructuralModel model;
  final int? selected;
  final ValueChanged<ModelMember?>? onSelect;
  final double height;

  @override
  State<ModelView> createState() => _ModelViewState();
}

class _ModelViewState extends State<ModelView> {
  late ViewProjection _view;
  ViewProjection _start = const ViewProjection();
  Offset _startFocal = Offset.zero;
  Size _size = Size.zero;

  bool get _is2d => widget.model.plane == 'XZ';

  @override
  void initState() {
    super.initState();
    _view = _is2d ? ViewProjection.front : ViewProjection.iso;
  }

  @override
  void didUpdateWidget(ModelView old) {
    super.didUpdateWidget(old);
    if (old.model.plane != widget.model.plane) {
      _view = _is2d ? ViewProjection.front : ViewProjection.iso;
    }
  }

  void _onScaleStart(ScaleStartDetails d) {
    _start = _view;
    _startFocal = d.localFocalPoint;
  }

  void _onScaleUpdate(ScaleUpdateDetails d) {
    final delta = d.localFocalPoint - _startFocal;
    setState(() {
      if (d.pointerCount >= 2 || _is2d) {
        _view = _start.copyWith(
          zoom: _start.zoom * d.scale,
          pan: _start.pan + delta,
        );
      } else {
        _view = _start.copyWith(
          yaw: _start.yaw - delta.dx * 0.01,
          pitch: _start.pitch + delta.dy * 0.01,
        );
      }
    });
  }

  void _onPointerSignal(PointerSignalEvent e) {
    if (e is PointerScrollEvent) {
      setState(() {
        _view = _view.copyWith(
          zoom: _view.zoom * math.pow(1.1, -e.scrollDelta.dy / 40),
        );
      });
    }
  }

  void _onTapUp(TapUpDetails d) {
    final picked = FittedView(widget.model, _view, _size).pick(d.localPosition);
    widget.onSelect?.call(picked);
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: SizedBox(
        height: widget.height,
        child: Stack(
          children: [
            Positioned.fill(
              child: LayoutBuilder(
                builder: (context, c) {
                  _size = c.biggest;
                  return Listener(
                    onPointerSignal: _onPointerSignal,
                    child: GestureDetector(
                      key: const Key('model-canvas'),
                      onScaleStart: _onScaleStart,
                      onScaleUpdate: _onScaleUpdate,
                      onTapUp: _onTapUp,
                      child: CustomPaint(
                        size: c.biggest,
                        painter: ModelPainter(
                          model: widget.model,
                          view: _view,
                          selected: widget.selected,
                          background: scheme.surfaceContainerLowest,
                          nodeColor: scheme.onSurface,
                          highlight: scheme.error,
                        ),
                      ),
                    ),
                  );
                },
              ),
            ),
            Positioned(
              right: 4,
              top: 4,
              child: Wrap(
                spacing: 2,
                children:
                    [
                          if (!_is2d) ...[
                            _ViewButton(
                              '3D',
                              t.view3d,
                              () => ViewProjection.iso,
                            ),
                            _ViewButton(
                              'XZ',
                              t.viewFront,
                              () => ViewProjection.front,
                            ),
                            _ViewButton(
                              'YZ',
                              t.viewSide,
                              () => ViewProjection.side,
                            ),
                            _ViewButton(
                              'XY',
                              t.viewPlan,
                              () => ViewProjection.plan,
                            ),
                          ] else
                            _ViewButton(
                              '⟲',
                              t.resetView,
                              () => ViewProjection.front,
                            ),
                        ]
                        .map(
                          (b) => b.build(
                            context,
                            (v) => setState(() => _view = v),
                          ),
                        )
                        .toList(),
              ),
            ),
            Positioned(
              left: 8,
              right: 8,
              bottom: 6,
              child: IgnorePointer(
                child: Text(
                  _is2d ? t.viewHint2d : t.viewHint3d,
                  maxLines: 2,
                  style: Theme.of(context).textTheme.labelSmall,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ViewButton {
  const _ViewButton(this.label, this.tooltip, this.view);

  final String label;
  final String tooltip;
  final ViewProjection Function() view;

  Widget build(BuildContext context, ValueChanged<ViewProjection> apply) =>
      Tooltip(
        message: tooltip,
        child: OutlinedButton(
          key: Key('view-$label'),
          style: OutlinedButton.styleFrom(
            minimumSize: const Size(40, 32),
            padding: const EdgeInsets.symmetric(horizontal: 8),
            visualDensity: VisualDensity.compact,
          ),
          onPressed: () => apply(view()),
          child: Text(label),
        ),
      );
}

class ModelPainter extends CustomPainter {
  ModelPainter({
    required this.model,
    required this.view,
    required this.selected,
    required this.background,
    required this.nodeColor,
    required this.highlight,
  });

  final StructuralModel model;
  final ViewProjection view;
  final int? selected;
  final Color background;
  final Color nodeColor;
  final Color highlight;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawRect(Offset.zero & size, Paint()..color = background);
    final fit = FittedView(model, view, size);
    for (final m in model.members) {
      final a = fit.node(m.nodeI), b = fit.node(m.nodeJ);
      if (a == null || b == null) continue;
      final isSel = m.id == selected;
      final paint = Paint()
        ..color = isSel
            ? highlight
            : (roleColors[m.role] ?? roleColors['other']!)
        ..strokeWidth = isSel ? 4 : (m.element == 'truss' ? 1.4 : 2.2)
        ..strokeCap = StrokeCap.round;
      if (m.section == null && !isSel) {
        _dashed(canvas, a, b, paint);
      } else {
        canvas.drawLine(a, b, paint);
      }
    }
    final nodePaint = Paint()..color = nodeColor;
    for (final n in model.nodes) {
      final p = fit.node(n.id);
      if (p != null) canvas.drawCircle(p, 1.8, nodePaint);
    }
    for (final s in model.supports) {
      final p = fit.node(s.node);
      if (p == null) continue;
      final paint = Paint()
        ..color = nodeColor
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.5;
      if (s.fixity == 'fixed') {
        canvas.drawRect(
          Rect.fromCenter(center: p + const Offset(0, 5), width: 14, height: 8),
          paint,
        );
      } else {
        final path = Path()
          ..moveTo(p.dx, p.dy)
          ..lineTo(p.dx - 7, p.dy + 10)
          ..lineTo(p.dx + 7, p.dy + 10)
          ..close();
        canvas.drawPath(path, paint);
      }
    }
  }

  void _dashed(Canvas canvas, Offset a, Offset b, Paint paint) {
    final d = b - a;
    final len = d.distance;
    if (len == 0) return;
    const dash = 6.0, gap = 4.0;
    final u = d / len;
    for (var s = 0.0; s < len; s += dash + gap) {
      canvas.drawLine(a + u * s, a + u * math.min(s + dash, len), paint);
    }
  }

  @override
  bool shouldRepaint(ModelPainter old) =>
      old.model != model ||
      old.view != view ||
      old.selected != selected ||
      old.background != background;
}

/// Colour key for the member roles present in [model].
class RoleLegend extends StatelessWidget {
  const RoleLegend({super.key, required this.model});

  final StructuralModel model;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Wrap(
      spacing: 12,
      runSpacing: 4,
      children: [
        for (final role in model.roleCounts.keys)
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(width: 14, height: 4, color: roleColors[role]),
              const SizedBox(width: 4),
              Text(
                roleLabel(t, role),
                style: Theme.of(context).textTheme.labelSmall,
              ),
            ],
          ),
        Text(t.dashedUnassigned, style: Theme.of(context).textTheme.labelSmall),
      ],
    );
  }
}
