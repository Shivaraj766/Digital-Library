import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../../core/config/app_config.dart';
import '../../core/network/api_client.dart';

final configProvider = Provider<AppConfig>(
  (ref) => throw StateError('Config not initialized'),
);
final supabaseProvider = Provider<SupabaseClient?>(
  (ref) => ref.watch(configProvider).hasAuth ? Supabase.instance.client : null,
);
final authEventsProvider = StreamProvider<AuthState>(
  (ref) =>
      ref.watch(supabaseProvider)?.auth.onAuthStateChange ??
      const Stream.empty(),
);
final userProvider = Provider<User?>((ref) {
  ref.watch(authEventsProvider);
  return ref.watch(supabaseProvider)?.auth.currentUser;
});
final apiProvider = Provider<ApiClient>((ref) {
  final client = ApiClient(
    ref.watch(configProvider),
    ref.watch(supabaseProvider),
  );
  ref.onDispose(client.dispose);
  return client;
});
