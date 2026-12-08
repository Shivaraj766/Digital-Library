import 'package:flutter/material.dart';

import '../theme/library_theme.dart';

class LibraryCard extends StatelessWidget {
  const LibraryCard({
    super.key,
    required this.child,
    this.onTap,
    this.selected = false,
    this.padding = const EdgeInsets.all(20),
  });
  final Widget child;
  final VoidCallback? onTap;
  final bool selected;
  final EdgeInsets padding;
  @override
  Widget build(BuildContext context) => Semantics(
    selected: selected,
    button: onTap != null,
    child: AnimatedContainer(
      duration: MediaQuery.disableAnimationsOf(context)
          ? Duration.zero
          : const Duration(milliseconds: 200),
      decoration: BoxDecoration(
        color: selected
            ? cyan.withValues(alpha: .15)
            : Colors.black.withValues(alpha: .6),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: selected ? cyan : const Color(0xff374151)),
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(12),
          child: Padding(padding: padding, child: child),
        ),
      ),
    ),
  );
}
