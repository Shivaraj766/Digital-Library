import 'dart:convert';

String safeReturnPath(String? value) {
  if (value == null || !value.startsWith('/') || value.startsWith('//')) {
    return '/';
  }
  try {
    var decoded = value;
    for (var i = 0; i < 10; i++) {
      final next = Uri.decodeComponent(decoded);
      if (next == decoded) break;
      decoded = next;
    }
    if (decoded.startsWith('//') ||
        decoded.contains('\\') ||
        decoded.runes.any((r) => r < 32 || r == 127)) {
      return '/';
    }
    final uri = Uri.parse(value);
    if (uri.hasAuthority || uri.hasScheme) return '/';
    return value;
  } catch (_) {
    return '/';
  }
}

String? validateEmail(String? value) =>
    value != null &&
        value.trim().length <= 254 &&
        RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(value.trim())
    ? null
    : 'Enter a valid email address.';
String? validatePassword(String? value, {bool login = false}) =>
    value != null &&
        value.length >= (login ? 1 : 6) &&
        utf8.encode(value).length <= 72
    ? null
    : 'Use at least 6 characters and at most 72 bytes.';
