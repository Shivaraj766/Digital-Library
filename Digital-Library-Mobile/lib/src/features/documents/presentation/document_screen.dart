import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';
import 'package:pdfrx/pdfrx.dart';
import 'package:share_plus/share_plus.dart';

import '../../../shared/widgets/library_scaffold.dart';

class DocumentScreen extends StatefulWidget {
  const DocumentScreen({super.key, required this.url, required this.title});
  final String url, title;
  @override
  State<DocumentScreen> createState() => _DocumentState();
}

class _DocumentState extends State<DocumentScreen> {
  final cancel = CancelToken();
  final dio = Dio(
    BaseOptions(
      connectTimeout: const Duration(seconds: 15),
      receiveTimeout: const Duration(seconds: 60),
    ),
  );
  File? file;
  Directory? directory;
  String? error;
  double? progress;
  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final uri = Uri.parse(widget.url);
      if (!['http', 'https'].contains(uri.scheme) ||
          uri.host.isEmpty ||
          uri.userInfo.isNotEmpty ||
          (kReleaseMode && uri.scheme != 'https')) {
        throw const FormatException('Invalid resource');
      }
      directory = await (await getTemporaryDirectory()).createTemp(
        'digital-library-',
      );
      if (!mounted) {
        await directory?.delete(recursive: true);
        return;
      }
      final name = widget.title.replaceAll(RegExp(r'[^a-zA-Z0-9 _.-]'), '_');
      final target = File(
        '${directory!.path}/${name.isEmpty ? 'document' : name}.pdf',
      );
      // No Supabase tokens are sent to third-party academic resource hosts.
      await dio.downloadUri(
        uri,
        target.path,
        cancelToken: cancel,
        onReceiveProgress: (received, total) {
          if (received > 100 * 1024 * 1024) {
            cancel.cancel('Document too large');
            return;
          }
          if (mounted) {
            setState(() => progress = total > 0 ? received / total : null);
          }
        },
      );
      final handle = await target.open();
      final header = await handle.read(5);
      await handle.close();
      if (String.fromCharCodes(header) != '%PDF-') {
        throw const FormatException('Not a PDF');
      }
      if (mounted) setState(() => file = target);
    } catch (_) {
      if (mounted) {
        setState(
          () => error = 'Unable to load this PDF. The link may be unavailable or require access in your browser.',
        );
      }
    }
  }

  @override
  void dispose() {
    cancel.cancel();
    dio.close(force: true);
    directory?.delete(recursive: true).catchError((_) => directory!);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => LibraryScaffold(
    title: '',
    actions: [
      if (file != null)
        IconButton(
          tooltip: 'Share document',
          onPressed: () async {
            try {
              await SharePlus.instance.share(
                ShareParams(files: [XFile(file!.path)], title: widget.title),
              );
            } catch (_) {
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text('Unable to share this document.'),
                  ),
                );
              }
            }
          },
          icon: const Icon(Icons.ios_share),
        ),
    ],
    child: error != null
        ? FailurePanel(message: error!)
        : file == null
        ? Center(child: CircularProgressIndicator(value: progress))
        : PdfViewer.file(file!.path),
  );
}
