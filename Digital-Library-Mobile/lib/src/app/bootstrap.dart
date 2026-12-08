import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../core/config/app_config.dart';
import '../core/storage/secure_session_storage.dart';
import '../shared/providers/services.dart';
import 'app.dart';

/// Produces non-secret, user-safe diagnostic details for startup failures.
String safeStartupReason(Object error) {
  if (error is FormatException && error.message.trim().isNotEmpty) {
    return error.message;
  }
  if (error is AuthException) {
    return 'Authentication initialization failed. Verify your public Supabase URL and publishable key.';
  }
  return 'Application initialization failed (${error.runtimeType}). Verify the build configuration and restart.';
}

Future<void> bootstrap() async {
  WidgetsFlutterBinding.ensureInitialized();
  final config = AppConfig.fromEnvironment();
  try {
    config.validate();
    if (config.hasAuth) {
      await Supabase.initialize(
        url: config.supabaseUrl.trim(),
        publishableKey: config.supabaseKey.trim(),
        authOptions: FlutterAuthClientOptions(
          localStorage: SecureSessionStorage(
            Uri.parse(config.supabaseUrl.trim()).host,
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
  } catch (error) {
    runApp(StartupErrorScreen(config: config, reason: safeStartupReason(error)));
  }
}

class StartupErrorScreen extends StatelessWidget {
  const StartupErrorScreen({
    super.key,
    required this.config,
    required this.reason,
  });

  final AppConfig config;
  final String reason;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      home: Scaffold(
        backgroundColor: const Color(0xff020817),
        body: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 460),
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Container(
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    color: const Color(0xff0f172a),
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(
                      color: const Color(0xffef4444).withValues(alpha: 0.45),
                    ),
                  ),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Digital Library could not start',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        reason,
                        style: const TextStyle(
                          color: Color(0xfffecaca),
                          fontSize: 14,
                          height: 1.4,
                        ),
                      ),
                      const SizedBox(height: 16),
                      const Text(
                        'Diagnostics (credentials hidden)',
                        style: TextStyle(
                          color: Color(0xff94a3b8),
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 8),
                      _DiagRow(label: 'APP_ENV', value: config.environment),
                      _DiagRow(
                        label: 'API_BASE_URL',
                        value: config.safeApiOrigin,
                      ),
                      _DiagRow(
                        label: 'SUPABASE_URL',
                        value: config.safeSupabaseHost,
                      ),
                      _DiagRow(
                        label: 'SUPABASE_KEY',
                        value: config.supabaseKey.trim().isNotEmpty
                            ? 'Configured'
                            : 'Missing',
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _DiagRow extends StatelessWidget {
  const _DiagRow({required this.label, required this.value});
  final String label, value;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 2),
    child: Row(
      children: [
        SizedBox(
          width: 112,
          child: Text(
            label,
            style: const TextStyle(color: Color(0xff94a3b8), fontSize: 12),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: const TextStyle(color: Colors.white, fontSize: 12),
          ),
        ),
      ],
    ),
  );
}
