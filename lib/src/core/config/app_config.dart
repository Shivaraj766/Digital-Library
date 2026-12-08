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
  static const authRedirect = 'digitallibrary://auth/callback';
  factory AppConfig.fromEnvironment() => const AppConfig(
    apiUrl: String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'http://127.0.0.1:3000',
    ),
    supabaseUrl: String.fromEnvironment('SUPABASE_URL'),
    supabaseKey: String.fromEnvironment('SUPABASE_PUBLISHABLE_KEY'),
    environment: String.fromEnvironment('APP_ENV', defaultValue: 'development'),
  );
  void validate({bool release = kReleaseMode}) {
    final uri = Uri.tryParse(apiUrl);
    if (uri == null ||
        !['http', 'https'].contains(uri.scheme) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        !['', '/'].contains(uri.path)) {
      throw const FormatException('API_BASE_URL must be an HTTP(S) origin.');
    }
    if ((release || environment == 'production') && uri.scheme != 'https') {
      throw const FormatException('Production requires an HTTPS API origin.');
    }
    if (supabaseUrl.isEmpty != supabaseKey.isEmpty) {
      throw const FormatException('Provide both public Supabase settings.');
    }
    if (hasAuth && Uri.tryParse(supabaseUrl)?.scheme != 'https') {
      throw const FormatException('Supabase requires HTTPS.');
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
    if (supabaseKey.startsWith('sb_secret_')) {
      throw const FormatException('Server credentials are forbidden.');
    }
  }
}
