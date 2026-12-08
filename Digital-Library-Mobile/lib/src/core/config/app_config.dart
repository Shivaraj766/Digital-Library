import 'dart:convert';

import 'package:flutter/foundation.dart';

class AppConfig {
  const AppConfig({
    required this.apiUrl,
    this.supabaseUrl = '',
    this.supabaseKey = '',
    this.environment = 'development',
  });
  final String apiUrl, supabaseUrl, supabaseKey, environment;
  bool get hasAuth => supabaseUrl.isNotEmpty && supabaseKey.isNotEmpty;
  bool get isProduction => environment == 'production';
  static const authRedirect = 'digitallibrary://auth/callback';
  static const _allowedEnvs = {'development', 'staging', 'production'};

  factory AppConfig.fromEnvironment() => const AppConfig(
    apiUrl: String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'http://127.0.0.1:3000',
    ),
    supabaseUrl: String.fromEnvironment('SUPABASE_URL'),
    supabaseKey: String.fromEnvironment('SUPABASE_PUBLISHABLE_KEY'),
    environment: String.fromEnvironment('APP_ENV', defaultValue: 'development'),
  );

  /// Safe non-secret summary of the API origin (scheme + host[:port]).
  String get safeApiOrigin {
    final uri = Uri.tryParse(apiUrl.trim());
    if (uri == null || uri.scheme.isEmpty || uri.host.isEmpty) {
      return 'Invalid URL';
    }
    return uri.hasPort ? '${uri.scheme}://${uri.host}:${uri.port}' : '${uri.scheme}://${uri.host}';
  }

  /// Safe non-secret summary of the Supabase host without keys or query strings.
  String get safeSupabaseHost {
    if (supabaseUrl.trim().isEmpty) return 'Not configured';
    final uri = Uri.tryParse(supabaseUrl.trim());
    if (uri == null || uri.host.isEmpty) return 'Invalid URL';
    return '${uri.scheme}://${uri.host}';
  }

  static bool isLocalOrPrivateHost(String rawHost) {
    final host = rawHost.trim().toLowerCase();
    if (host.isEmpty) return true;
    if (host == 'localhost' ||
        host.endsWith('.localhost') ||
        host.endsWith('.local') ||
        host == '127.0.0.1' ||
        host == '0.0.0.0' ||
        host == '::1' ||
        host == '10.0.2.2' ||
        host == '10.0.3.2') {
      return true;
    }
    final octets = host.split('.');
    if (octets.length == 4) {
      final a = int.tryParse(octets[0]);
      final b = int.tryParse(octets[1]);
      final c = int.tryParse(octets[2]);
      final d = int.tryParse(octets[3]);
      if (a != null &&
          b != null &&
          c != null &&
          d != null &&
          a >= 0 &&
          a <= 255 &&
          b >= 0 &&
          b <= 255 &&
          c >= 0 &&
          c <= 255 &&
          d >= 0 &&
          d <= 255) {
        if (a == 127 || a == 10 || a == 0) return true;
        if (a == 192 && b == 168) return true;
        if (a == 172 && b >= 16 && b <= 31) return true;
        if (a == 169 && b == 254) return true;
      }
    }
    return false;
  }

  void validate({bool release = kReleaseMode}) {
    if (!_allowedEnvs.contains(environment)) {
      throw FormatException('Unsupported APP_ENV "$environment".');
    }
    final prod = release || isProduction;
    final uri = Uri.tryParse(apiUrl.trim());
    if (uri == null ||
        !['http', 'https'].contains(uri.scheme) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        !['', '/'].contains(uri.path)) {
      throw const FormatException('API_BASE_URL must be an HTTP(S) origin.');
    }
    if (prod && uri.scheme != 'https') {
      throw const FormatException(
        'Production builds require an HTTPS API_BASE_URL (check --dart-define-from-file).',
      );
    }
    if (prod && isLocalOrPrivateHost(uri.host)) {
      throw const FormatException(
        'Production API_BASE_URL cannot target localhost, loopback, or a private network host.',
      );
    }
    if (supabaseUrl.trim().isEmpty != supabaseKey.trim().isEmpty) {
      throw const FormatException('Provide both public Supabase settings.');
    }
    if (isProduction && !hasAuth) {
      throw const FormatException(
        'Production builds require SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY.',
      );
    }
    if (hasAuth) {
      final supaUri = Uri.tryParse(supabaseUrl.trim());
      if (supaUri == null ||
          supaUri.scheme != 'https' ||
          supaUri.host.isEmpty ||
          supaUri.userInfo.isNotEmpty ||
          supaUri.hasQuery ||
          supaUri.hasFragment) {
        throw const FormatException('Supabase requires HTTPS.');
      }
      if (prod && isLocalOrPrivateHost(supaUri.host)) {
        throw const FormatException(
          'Production SUPABASE_URL cannot target localhost or a private host.',
        );
      }
    }
    if (supabaseKey.startsWith('sb_secret_')) {
      throw const FormatException('Server credentials are forbidden.');
    }
    if (supabaseKey.split('.').length == 3) {
      try {
        final payload = jsonDecode(
          utf8.decode(
            base64Url.decode(base64Url.normalize(supabaseKey.split('.')[1])),
          ),
        );
        if (payload is! Map || payload['role'] != 'anon') {
          throw const FormatException(
            'Only a public anonymous key may be supplied.',
          );
        }
      } catch (_) {
        throw const FormatException(
          'Only a valid public anonymous key may be supplied.',
        );
      }
    }
  }
}
