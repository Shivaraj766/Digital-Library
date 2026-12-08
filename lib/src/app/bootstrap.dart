import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../core/config/app_config.dart';
import '../core/storage/secure_session_storage.dart';
import '../shared/providers/services.dart';
import 'app.dart';

Future<void> bootstrap() async {
  WidgetsFlutterBinding.ensureInitialized();
  final config = AppConfig.fromEnvironment();
  try {
    config.validate();
    if (config.hasAuth) {
      await Supabase.initialize(
        url: config.supabaseUrl,
        publishableKey: config.supabaseKey,
        authOptions: FlutterAuthClientOptions(
          localStorage: SecureSessionStorage(
            Uri.parse(config.supabaseUrl).host,
          ),
          detectSessionInUriPredicate: (uri) =>
              uri.scheme == 'digitallibrary' &&
              uri.host == 'auth' &&
              uri.path == '/callback',
        ),
      );
    }
    runApp(
      ProviderScope(
        overrides: [configProvider.overrideWithValue(config)],
        child: const LibraryApp(),
      ),
    );
  } catch (_) {
    runApp(
      const MaterialApp(
        home: Scaffold(
          body: SafeArea(
            child: Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'Digital Library could not start. Check the app configuration and restart.',
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
