import 'package:flutter/material.dart';

import '../theme/library_theme.dart';

/// Native rendering of the website's Lucide BookOpen geometry (24-unit viewbox).
class LibraryLogo extends StatelessWidget {
  const LibraryLogo({super.key, this.size = 24, this.framed = false});
  final double size;
  final bool framed;
  @override
  Widget build(BuildContext context) {
    final mark = SizedBox(
      width: size,
      height: size,
      child: CustomPaint(painter: _BookPainter()),
    );
    if (!framed) return mark;
    return Container(
      padding: EdgeInsets.all(size / 3),
      decoration: BoxDecoration(
        color: cyan.withValues(alpha: .1),
        border: Border.all(color: cyan.withValues(alpha: .3)),
        borderRadius: BorderRadius.circular(size / 2.4),
      ),
      child: mark,
    );
  }
}

class _BookPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.width / 24, size.height / 24);
    final paint = Paint()
      ..color = cyan
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..strokeJoin = StrokeJoin.round
      ..strokeCap = StrokeCap.round;
    canvas.drawPath(
      Path()
        ..moveTo(12, 7)
        ..cubicTo(12, 4, 9, 3, 6, 3)
        ..lineTo(2, 3)
        ..lineTo(2, 20)
        ..lineTo(6, 20)
        ..cubicTo(9, 20, 12, 21, 12, 22)
        ..moveTo(12, 7)
        ..cubicTo(12, 4, 15, 3, 18, 3)
        ..lineTo(22, 3)
        ..lineTo(22, 20)
        ..lineTo(18, 20)
        ..cubicTo(15, 20, 12, 21, 12, 22)
        ..moveTo(12, 7)
        ..lineTo(12, 22),
      paint,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
