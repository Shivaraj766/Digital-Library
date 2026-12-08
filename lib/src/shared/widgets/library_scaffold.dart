import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../design_system/theme/library_theme.dart';
import '../../design_system/widgets/library_logo.dart';

class LibraryScaffold extends StatelessWidget {
  const LibraryScaffold({
    super.key,
    required this.title,
    required this.child,
    this.subtitle,
    this.actions,
    this.home = false,
    this.floatingActionButton,
  });
  final String title;
  final String? subtitle;
  final Widget child;
  final List<Widget>? actions;
  final bool home;
  final Widget? floatingActionButton;
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      leadingWidth: home ? 56 : 72,
      leading: home
          ? const Center(child: LibraryLogo(framed: true, size: 22))
          : Padding(
              padding: const EdgeInsets.only(left: 12, top: 8, bottom: 8),
              child: InkWell(
                borderRadius: BorderRadius.circular(8),
                onTap: () =>
                    context.canPop() ? context.pop() : context.go('/'),
                child: Tooltip(
                  message: 'Go back',
                  child: Container(
                    decoration: BoxDecoration(
                      color: Colors.black.withValues(alpha: .5),
                      border: Border.all(color: const Color(0xff06b6d4)),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    alignment: Alignment.center,
                    child: const Icon(Icons.arrow_back, size: 20, color: cyan),
                  ),
                ),
              ),
            ),
      title: home
          ? const Text(
              'Digital Library',
              style: TextStyle(
                color: Colors.white,
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            )
          : null,
      actions:
          actions ??
          [
            Padding(
              padding: const EdgeInsets.only(right: 12),
              child: IconButton(
                tooltip: 'Digital Library home',
                icon: const LibraryLogo(framed: true, size: 22),
                onPressed: () => context.go('/'),
              ),
            ),
          ],
      bottom: const PreferredSize(
        preferredSize: Size.fromHeight(1),
        child: Divider(height: 1, color: Color(0xff06b6d4)),
      ),
    ),
    floatingActionButton: floatingActionButton,
    body: DecoratedBox(
      decoration: BoxDecoration(
        gradient: home
            ? const RadialGradient(
                radius: 1,
                colors: [Color(0xff001122), Color(0xff000611), Colors.black],
                stops: [0, .5, 1],
              )
            : const LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [Colors.black, navy, Colors.black],
                stops: [0, .6, 1],
              ),
      ),
      child: SafeArea(
        child: Column(
          children: [
            if (title.isNotEmpty)
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 28, 16, 24),
                child: Column(
                  children: [
                    Text(
                      title,
                      textAlign: TextAlign.center,
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                    if (subtitle != null)
                      Padding(
                        padding: const EdgeInsets.only(top: 8),
                        child: Text(
                          subtitle!,
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: cyan),
                        ),
                      ),
                  ],
                ),
              ),
            Expanded(child: child),
          ],
        ),
      ),
    ),
  );
}

class FailurePanel extends StatelessWidget {
  const FailurePanel({super.key, required this.message, this.onRetry});
  final String message;
  final VoidCallback? onRetry;
  @override
  Widget build(BuildContext context) => Center(
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.info_outline, color: cyan),
          const SizedBox(height: 12),
          Text(message, textAlign: TextAlign.center),
          if (onRetry != null)
            TextButton(onPressed: onRetry, child: const Text('Retry')),
        ],
      ),
    ),
  );
}
