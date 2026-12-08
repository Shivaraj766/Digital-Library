import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../design_system/theme/library_theme.dart';
import 'router/app_router.dart';

class LibraryApp extends ConsumerWidget {
  const LibraryApp({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) => MaterialApp.router(
    title: 'Digital Library',
    debugShowCheckedModeBanner: false,
    theme: libraryTheme(),
    routerConfig: ref.watch(routerProvider),
  );
}
