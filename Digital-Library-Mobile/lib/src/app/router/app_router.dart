import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../../shared/providers/services.dart';
import '../../core/authentication/validation.dart';
import '../../features/home/presentation/home_screen.dart';
import '../../features/subjects/presentation/catalog_screen.dart';
import '../../features/auth/presentation/auth_screen.dart';
import '../../features/resources/presentation/materials_screen.dart';
import '../../features/chitti/presentation/chitti_screen.dart';
import '../../features/documents/presentation/document_screen.dart';

class RouterRefresh extends ChangeNotifier {
  void refresh() => notifyListeners();
}

class RecoveryProof extends ChangeNotifier {
  DateTime? _expires;
  bool get active => _expires?.isAfter(DateTime.now()) == true;
  void grant() {
    _expires = DateTime.now().add(const Duration(minutes: 15));
    notifyListeners();
  }

  void clear() {
    _expires = null;
    notifyListeners();
  }
}

final recoveryProvider = Provider((ref) {
  final proof = RecoveryProof();
  ref.onDispose(proof.dispose);
  return proof;
});
final routerProvider = Provider<GoRouter>((ref) {
  final client = ref.watch(supabaseProvider);
  final refresh = RouterRefresh();
  final router = GoRouter(
    refreshListenable: refresh,
    redirect: (context, state) {
      if (state.uri.scheme == 'digitallibrary') return '/';
      if (state.matchedLocation == '/subject-pdfs' &&
          client?.auth.currentSession == null) {
        return Uri(
          path: '/login',
          queryParameters: {'next': state.uri.toString()},
        ).toString();
      }
      return null;
    },
    routes: [
      GoRoute(path: '/', builder: (_, s) => const HomeScreen()),
      for (final stage in [
        'branches',
        'years',
        'semesters',
        'subjects',
        'units',
      ])
        GoRoute(
          path: '/$stage',
          builder: (_, s) =>
              CatalogScreen(stage: stage, query: s.uri.queryParameters),
        ),
      for (final mode in [
        'login',
        'signup',
        'forgot-password',
        'reset-password',
      ])
        GoRoute(
          path: '/$mode',
          builder: (_, s) => AuthScreen(
            key: ValueKey(mode),
            mode: mode,
            next: safeReturnPath(s.uri.queryParameters['next']),
          ),
        ),
      GoRoute(
        path: '/subject-pdfs',
        builder: (_, s) => MaterialsScreen(query: s.uri.queryParameters),
      ),
      GoRoute(path: '/chitti', builder: (_, s) => const ChittiScreen()),
      GoRoute(
        path: '/document',
        builder: (_, s) => DocumentScreen(
          url: s.uri.queryParameters['url'] ?? '',
          title: s.uri.queryParameters['title'] ?? 'Document',
        ),
      ),
      GoRoute(path: '/callback', redirect: (_, s) => '/'),
    ],
    errorBuilder: (context, state) => Scaffold(
      backgroundColor: const Color(0xfff3f4f6),
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              '404',
              style: TextStyle(fontSize: 64, color: Color(0xff0ea5e9)),
            ),
            const Text(
              'Soonly Updating Brother',
              style: TextStyle(color: Color(0xff64748b)),
            ),
            TextButton(
              onPressed: () => context.go('/'),
              child: const Text('Return to Home'),
            ),
          ],
        ),
      ),
    ),
  );
  final subscription = client?.auth.onAuthStateChange.listen((event) {
    refresh.refresh();
    if (event.event == AuthChangeEvent.passwordRecovery) {
      ref.read(recoveryProvider).grant();
      router.go('/reset-password');
    }
    if (event.event == AuthChangeEvent.signedOut) {
      ref.read(recoveryProvider).clear();
    }
  });
  ref.onDispose(() {
    subscription?.cancel();
    router.dispose();
    refresh.dispose();
  });
  return router;
});
