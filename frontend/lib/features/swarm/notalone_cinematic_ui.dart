import 'dart:math' as math;
import 'dart:ui';

import 'package:flutter/material.dart';

/// Cinematic NotAlone look — coded from product plates, not baked PNGs.
class NotAlonePalette {
  static const cyan = Color(0xFF22D3EE);
  static const violet = Color(0xFFA855F7);
  static const indigo = Color(0xFF6366F1);
  static const deep = Color(0xFF050816);
  static const glass = Color(0x66101830);
  static const glassBorder = Color(0x44A5B4FC);
}

class NotAloneGlassPanel extends StatelessWidget {
  const NotAloneGlassPanel({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(18),
    this.borderRadius = 20,
    this.borderGradient,
  });

  final Widget child;
  final EdgeInsets padding;
  final double borderRadius;
  final Gradient? borderGradient;

  @override
  Widget build(BuildContext context) {
    final radius = BorderRadius.circular(borderRadius);
    final border = borderGradient ??
        const LinearGradient(
          colors: [NotAlonePalette.cyan, NotAlonePalette.violet, NotAlonePalette.indigo],
        );
    return Container(
      decoration: BoxDecoration(
        borderRadius: radius,
        gradient: border,
        boxShadow: [
          BoxShadow(
            color: NotAlonePalette.cyan.withValues(alpha: 0.12),
            blurRadius: 24,
            spreadRadius: -4,
          ),
          BoxShadow(
            color: NotAlonePalette.violet.withValues(alpha: 0.1),
            blurRadius: 32,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      padding: const EdgeInsets.all(1.2),
      child: ClipRRect(
        borderRadius: radius,
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 18, sigmaY: 18),
          child: Container(
            width: double.infinity,
            padding: padding,
            decoration: BoxDecoration(
              color: NotAlonePalette.glass,
              borderRadius: radius,
            ),
            child: child,
          ),
        ),
      ),
    );
  }
}

class NotAloneRing extends StatelessWidget {
  const NotAloneRing({
    super.key,
    this.size = 120,
    this.stroke = 3.5,
    this.glow = true,
    this.child,
    this.tilt = 1.0,
    this.hero = false,
  });

  final double size;
  final double stroke;
  final bool glow;
  final Widget? child;
  /// 1.0 = circle, ~0.58 = cinematic tilt like product plates.
  final double tilt;
  final bool hero;

  @override
  Widget build(BuildContext context) {
    final painter = _NotAloneRingPainter(stroke: hero ? 2.2 : stroke, glow: glow, hero: hero);
    final ring = SizedBox(
      width: size,
      height: size,
      child: CustomPaint(
        painter: painter,
        child: child != null ? Center(child: child) : null,
      ),
    );
    if (tilt >= 0.99) return ring;
    return SizedBox(
      width: size,
      height: size * (0.42 + tilt * 0.35),
      child: Center(
        child: Transform(
          alignment: Alignment.center,
          transform: Matrix4.diagonal3Values(1.0, tilt, 1.0),
          child: ring,
        ),
      ),
    );
  }
}

/// Cinematic press target — hollow glowing ring, no icon (shot 01).
class NotAloneHeroRing extends StatelessWidget {
  const NotAloneHeroRing({
    super.key,
    required this.size,
    this.pulse = 0,
    this.active = false,
  });

  final double size;
  final double pulse;
  final bool active;

  @override
  Widget build(BuildContext context) {
    final s = (active ? size * 1.03 : size) * (1 + pulse * 0.012);
    return NotAloneRing(size: s, hero: true, glow: true);
  }
}

class _NotAloneRingPainter extends CustomPainter {
  _NotAloneRingPainter({required this.stroke, required this.glow, this.hero = false});

  final double stroke;
  final bool glow;
  final bool hero;

  static const _heroColors = [
    Color(0xFF22D3EE),
    Color(0xFF38BDF8),
    Color(0xFF6366F1),
    Color(0xFFA855F7),
    Color(0xFFEC4899),
    Color(0xFF22D3EE),
  ];

  static const _defaultColors = [
    NotAlonePalette.cyan,
    NotAlonePalette.violet,
    NotAlonePalette.indigo,
    NotAlonePalette.cyan,
  ];

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = size.width / 2 - stroke * (hero ? 1.2 : 1);
    final rect = Rect.fromCircle(center: center, radius: radius);
    final colors = hero ? _heroColors : _defaultColors;

    if (glow) {
      for (final layer in [
        (stroke * 4.2, hero ? 28.0 : 14.0),
        (stroke * 2.6, hero ? 14.0 : 8.0),
      ]) {
        final w = layer.$1;
        final blur = layer.$2;
        final glowPaint = Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = w
          ..maskFilter = MaskFilter.blur(BlurStyle.normal, blur)
          ..shader = SweepGradient(startAngle: -math.pi / 2, colors: colors).createShader(rect);
        canvas.drawCircle(center, radius, glowPaint);
      }
    }

    final ringPaint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..strokeCap = StrokeCap.round
      ..shader = SweepGradient(startAngle: -math.pi / 2, colors: colors).createShader(rect);
    canvas.drawCircle(center, radius, ringPaint);
  }

  @override
  bool shouldRepaint(covariant _NotAloneRingPainter oldDelegate) =>
      oldDelegate.stroke != stroke || oldDelegate.glow != glow || oldDelegate.hero != hero;
}

class NotAloneBrandRow extends StatelessWidget {
  const NotAloneBrandRow({super.key, this.showPro = true});

  final bool showPro;

  @override
  Widget build(BuildContext context) {
    return FittedBox(
      fit: BoxFit.scaleDown,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        mainAxisSize: MainAxisSize.min,
        children: [
          const NotAloneRing(size: 22, stroke: 2, glow: false),
          const SizedBox(width: 8),
          const Text(
            'NotAlone',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w600,
              color: Colors.white,
              letterSpacing: 0.3,
            ),
          ),
          if (showPro) ...[
            const SizedBox(width: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: NotAlonePalette.violet.withValues(alpha: 0.35),
                borderRadius: BorderRadius.circular(999),
                border: Border.all(color: NotAlonePalette.violet.withValues(alpha: 0.6)),
              ),
              child: const Text('PRO', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w700, color: Colors.white)),
            ),
          ],
        ],
      ),
    );
  }
}

class NotAloneGradientPill extends StatelessWidget {
  const NotAloneGradientPill({
    super.key,
    required this.label,
    this.onPressed,
    this.onLongPress,
    this.compact = false,
  });

  final String label;
  final VoidCallback? onPressed;
  final VoidCallback? onLongPress;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final enabled = onPressed != null || onLongPress != null;
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: enabled ? onPressed : null,
        onLongPress: enabled ? onLongPress : null,
        borderRadius: BorderRadius.circular(999),
        child: Ink(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(999),
            gradient: enabled
                ? const LinearGradient(
                    colors: [Color(0xFF2563EB), Color(0xFF7C3AED)],
                  )
                : LinearGradient(
                    colors: [
                      Colors.white.withValues(alpha: 0.12),
                      Colors.white.withValues(alpha: 0.08),
                    ],
                  ),
            boxShadow: enabled
                ? [
                    BoxShadow(
                      color: NotAlonePalette.indigo.withValues(alpha: 0.35),
                      blurRadius: 16,
                      offset: const Offset(0, 4),
                    ),
                  ]
                : null,
          ),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 48),
            child: Padding(
              padding: EdgeInsets.symmetric(
                horizontal: compact ? 16 : 20,
                vertical: compact ? 12 : 14,
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: compact ? 13 : 15,
                        fontWeight: FontWeight.w600,
                        color: Colors.white.withValues(alpha: enabled ? 1 : 0.45),
                      ),
                    ),
                  ),
                  Icon(Icons.chevron_right_rounded, color: Colors.white.withValues(alpha: enabled ? 0.9 : 0.35), size: compact ? 20 : 22),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class NotAloneGhostPill extends StatelessWidget {
  const NotAloneGhostPill({super.key, required this.label, this.icon});

  final String label;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: Colors.white.withValues(alpha: 0.22)),
        color: Colors.white.withValues(alpha: 0.06),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 14, color: Colors.white70),
            const SizedBox(width: 6),
          ],
          Text(label, style: const TextStyle(fontSize: 11, color: Colors.white70)),
        ],
      ),
    );
  }
}

/// Phone-shaped stage for Human Flow — one surface, no duplicate landing.
class NotAlonePhoneStage extends StatelessWidget {
  const NotAlonePhoneStage({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final maxW = constraints.maxWidth.isFinite
            ? constraints.maxWidth.clamp(0.0, 390.0)
            : 390.0;
        return Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: maxW),
            child: Container(
              width: double.infinity,
              margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: NotAlonePalette.deep,
                borderRadius: BorderRadius.circular(28),
                border: Border.all(color: Colors.white.withValues(alpha: 0.08)),
                boxShadow: [
                  BoxShadow(
                    color: NotAlonePalette.indigo.withValues(alpha: 0.2),
                    blurRadius: 40,
                    offset: const Offset(0, 12),
                  ),
                ],
              ),
              clipBehavior: Clip.antiAlias,
              child: child,
            ),
          ),
        );
      },
    );
  }
}
