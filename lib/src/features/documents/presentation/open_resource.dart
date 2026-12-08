import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

Future<void> openResource(
  BuildContext context,
  dynamic value,
  String title, {
  bool external = false,
}) async {
  final uri = value is String ? Uri.tryParse(value) : null;
  if (uri == null ||
      !['http', 'https'].contains(uri.scheme) ||
      uri.host.isEmpty ||
      uri.userInfo.isNotEmpty) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('This document is not available yet.')),
    );
    return;
  }
  // A Drive folder/view page is not a PDF byte stream; open its real URL externally.
  if (!external && uri.path.toLowerCase().endsWith('.pdf')) {
    context.push(
      Uri(
        path: '/document',
        queryParameters: {'url': uri.toString(), 'title': title},
      ).toString(),
    );
    return;
  }
  try {
    if (!await launchUrl(uri, mode: LaunchMode.externalApplication)) {
      throw StateError('Could not open');
    }
  } catch (_) {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Unable to open this resource. Please try again.'),
        ),
      );
    }
  }
}
