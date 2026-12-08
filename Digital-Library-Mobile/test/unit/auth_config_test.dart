import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:digital_library/src/app/bootstrap.dart';
import 'package:digital_library/src/core/authentication/validation.dart';
import 'package:digital_library/src/core/config/app_config.dart';

void main() {
  test('legacy privileged Supabase keys are rejected', () {
    final payload = base64Url
        .encode(utf8.encode(jsonEncode({'role': 'service_role'})))
        .replaceAll('=', '');
    expect(
      () => AppConfig(
        apiUrl: 'https://library.example',
        supabaseUrl: 'https://project.supabase.co',
        supabaseKey: 'header.$payload.signature',
      ).validate(),
      throwsFormatException,
    );
  });
  test('redirects remain local after decoding', () {
    for (final path in [
      'https://evil.example',
      '//evil.example',
      '/%2fevil.example',
      '/a%5cb',
      '/a%0ab',
      '/%252fevil.example',
    ]) {
      expect(safeReturnPath(path), '/');
    }
    expect(
      safeReturnPath('/subject-pdfs?subject=Math'),
      '/subject-pdfs?subject=Math',
    );
  });
  test('password limit uses UTF-8 bytes', () {
    expect(validatePassword('é' * 37), isNotNull);
    expect(validatePassword('abcdef'), isNull);
    expect(validatePassword('abc'), isNotNull);
  });
  test('email validation rejects malformed inputs', () {
    expect(validateEmail('student@example.edu'), isNull);
    expect(validateEmail('bad@'), isNotNull);
  });
  test('production config rejects cleartext and embedded credentials', () {
    for (final url in [
      'http://example.com',
      'https://user:pass@example.com',
      'https://example.com?token=secret',
    ]) {
      expect(
        () => AppConfig(apiUrl: url).validate(release: true),
        throwsFormatException,
      );
    }
    expect(
      () =>
          const AppConfig(apiUrl: 'https://library.example')
              .validate(release: true),
      returnsNormally,
    );
  });
  test('partial auth config fails safely', () {
    expect(
      () => const AppConfig(
        apiUrl: 'https://library.example',
        supabaseUrl: 'https://project.supabase.co',
      ).validate(),
      throwsFormatException,
    );
  });
  test('production rejects localhost, loopback, emulator, and private hosts', () {
    for (final url in [
      'https://localhost:3000',
      'https://127.0.0.1:3000',
      'https://10.0.2.2:3000',
      'https://192.168.1.42:3000',
      'https://10.1.2.3',
      'https://172.16.0.5',
      'https://macbook.local',
      'http://127.0.0.1:3000',
    ]) {
      expect(
        () => AppConfig(
          apiUrl: url,
          environment: 'production',
          supabaseUrl: 'https://project.supabase.co',
          supabaseKey: 'sb_publishable_public_key',
        ).validate(),
        throwsFormatException,
      );
      expect(
        () => AppConfig(apiUrl: url).validate(release: true),
        throwsFormatException,
      );
    }
  });
  test('production environment requires Supabase settings and accepts sb_publishable', () {
    expect(
      () => const AppConfig(
        apiUrl: 'https://digital-library-x8wa.vercel.app',
        environment: 'production',
      ).validate(),
      throwsFormatException,
    );
    expect(
      () => const AppConfig(
        apiUrl: 'https://digital-library-x8wa.vercel.app',
        environment: 'production',
        supabaseUrl: 'https://project.supabase.co',
        supabaseKey: 'sb_secret_forbidden',
      ).validate(),
      throwsFormatException,
    );
    expect(
      () => const AppConfig(
        apiUrl: 'https://digital-library-x8wa.vercel.app',
        environment: 'production',
        supabaseUrl: 'https://project.supabase.co',
        supabaseKey: 'sb_publishable_test_key',
      ).validate(release: true),
      returnsNormally,
    );
  });
  test('startup diagnostic hides secrets and summarizes failure safely', () {
    const cfg = AppConfig(
      apiUrl: 'http://127.0.0.1:3000?secret=should_not_leak',
      environment: 'production',
      supabaseUrl: 'https://project.supabase.co',
      supabaseKey: 'sb_publishable_super_secret_token',
    );
    expect(cfg.safeApiOrigin, 'http://127.0.0.1:3000');
    expect(cfg.safeApiOrigin.contains('should_not_leak'), false);
    expect(
      safeStartupReason(const FormatException('Custom startup validation failure.')),
      'Custom startup validation failure.',
    );
  });
}
