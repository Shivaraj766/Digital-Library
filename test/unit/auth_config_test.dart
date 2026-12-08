import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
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
}
