import 'dart:async';
import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_markdown_plus/flutter_markdown_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:path_provider/path_provider.dart';

import '../../../design_system/theme/library_theme.dart';
import '../../../shared/providers/services.dart';
import '../../documents/presentation/open_resource.dart';
import '../application/chat_controller.dart';

class ChittiScreen extends ConsumerStatefulWidget {
  const ChittiScreen({super.key});
  @override
  ConsumerState<ChittiScreen> createState() => _ChittiState();
}

class _ChittiState extends ConsumerState<ChittiScreen>
    with WidgetsBindingObserver {
  final input = TextEditingController();
  final scroll = ScrollController();
  Timer? timer;
  bool foreground = true;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    Future.microtask(() => ref.read(chatProvider.notifier).refresh());
    timer = Timer.periodic(const Duration(seconds: 2), (_) {
      if (!foreground) return;
      final state = ref.read(chatProvider);
      if (state.documents.any(
        (d) => !['ready', 'failed'].contains(d['status']),
      )) {
        ref.read(chatProvider.notifier).refreshDocuments();
      }
    });
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    foreground = state == AppLifecycleState.resumed;
    if (foreground) ref.read(chatProvider.notifier).refresh();
  }

  @override
  void dispose() {
    timer?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    input.dispose();
    scroll.dispose();
    super.dispose();
  }

  Future<void> pick() async {
    try {
      final selection = await FilePicker.pickFiles(
        type: FileType.custom,
        allowedExtensions: ['pdf', 'docx', 'txt', 'pptx'],
      );
      if (!mounted || selection.isEmpty) return;
      final picked = selection.single;
      final limit = ref.read(chatProvider).maxBytes;
      final size = await picked.length();
      if (!mounted) return;
      if (size == null || size > limit) {
        ref
            .read(chatProvider.notifier)
            .report('The document is unreadable or exceeds the upload limit.');
        return;
      }
      final temporary = await (await getTemporaryDirectory()).createTemp(
        'library-upload-',
      );
      try {
        final target = File('${temporary.path}/upload');
        final sink = target.openWrite();
        try {
          var received = 0;
          await for (final bytes in picked.readAsByteStream()) {
            received += bytes.length;
            if (received > limit) {
              throw const FormatException('File exceeds upload limit');
            }
            sink.add(bytes);
          }
          await sink.flush();
        } finally {
          await sink.close();
        }
        if (!mounted) return;
        await ref
            .read(chatProvider.notifier)
            .upload(target.path, picked.name, await target.length());
      } finally {
        await temporary.delete(recursive: true);
      }
    } catch (_) {
      if (mounted) {
        ref
            .read(chatProvider.notifier)
            .report('Unable to read the selected file. Please try again.');
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(chatProvider),
        control = ref.read(chatProvider.notifier);
    final user = ref.watch(userProvider);
    ref.listen(userProvider, (previous, next) {
      if (previous?.id != next?.id) {
        Future.microtask(() => control.refresh());
      }
    });
    ref.listen(chatProvider, (previous, next) {
      if (previous?.messages != next.messages) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (scroll.hasClients && scroll.position.extentAfter < 200) {
            scroll.animateTo(
              scroll.position.maxScrollExtent,
              duration: const Duration(milliseconds: 150),
              curve: Curves.easeOut,
            );
          }
        });
      }
    });
    return Scaffold(
      backgroundColor: const Color(0xff0a0f1c),
      appBar: AppBar(
        automaticallyImplyLeading: false,
        backgroundColor: const Color(0xff0a0f1c),
        titleSpacing: 14,
        title: Row(
          children: [
            Container(
              width: 38,
              height: 38,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                gradient: const LinearGradient(
                  colors: [Color(0xff00bcd4), Color(0xff00e5ff)],
                ),
                boxShadow: [
                  BoxShadow(
                    color: const Color(0xff00bcd4).withValues(alpha: .45),
                    blurRadius: 12,
                  ),
                ],
              ),
              child: const Icon(
                Icons.smart_toy_outlined,
                color: Color(0xff0a0f1c),
                size: 20,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Chitti AI Assistant',
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: Color(0xff00e5ff),
                    ),
                  ),
                  Row(
                    children: [
                      Container(
                        width: 8,
                        height: 8,
                        margin: const EdgeInsets.only(right: 6),
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: state.online == true
                              ? const Color(0xff00bcd4)
                              : const Color(0xfff59e0b),
                        ),
                      ),
                      Text(
                        state.online == null
                            ? 'Checking connection…'
                            : state.online!
                            ? 'Online'
                            : 'Backend offline',
                        style: const TextStyle(
                          fontSize: 12,
                          color: Color(0xff00bcd4),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          if (user != null)
            _HeaderActionButton(
              tooltip: 'Manage uploaded documents',
              active: state.showDocuments,
              onPressed: control.togglePanel,
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.folder_open, size: 18),
                  const SizedBox(width: 4),
                  Text(
                    '${state.documents.length}',
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ),
          const SizedBox(width: 6),
          _HeaderActionButton(
            tooltip: 'Minimize chat',
            onPressed: () => context.pop(),
            child: const Icon(Icons.close, size: 18),
          ),
          const SizedBox(width: 12),
        ],
        bottom: const PreferredSize(
          preferredSize: Size.fromHeight(2),
          child: Divider(height: 2, thickness: 2, color: Color(0xff00bcd4)),
        ),
      ),
      body: DecoratedBox(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Color(0xff0a0f1c), Color(0xff1a1a2e), Color(0xff16213e)],
            stops: [0, 0.5, 1],
          ),
        ),
        child: SafeArea(
          child: Column(
            children: [
              Container(
                decoration: BoxDecoration(
                  color: const Color(0xe60a0f1c),
                  border: Border(
                    bottom: BorderSide(
                      color: const Color(0xff00bcd4).withValues(alpha: .25),
                    ),
                  ),
                ),
                child: SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  child: Row(
                    children: [
                      for (final mode in [
                        ('general', 'General', Icons.auto_awesome),
                        (
                          'documents',
                          'My Documents',
                          Icons.description_outlined,
                        ),
                        (
                          'library',
                          'Digital Library',
                          Icons.menu_book_outlined,
                        ),
                      ])
                        _ModeTab(
                          label: mode.$2,
                          icon: mode.$3,
                          selected: state.mode == mode.$1,
                          onTap: state.busy
                              ? null
                              : () => control.mode(mode.$1),
                        ),
                    ],
                  ),
                ),
              ),
              if (state.error != null)
                Material(
                  color: const Color(0xff451a24),
                  child: Row(
                    children: [
                      Expanded(
                        child: Padding(
                          padding: const EdgeInsets.all(12),
                          child: Text(
                            state.error!,
                            style: const TextStyle(color: Color(0xfffecaca)),
                          ),
                        ),
                      ),
                      IconButton(
                        tooltip: 'Dismiss error',
                        onPressed: control.dismiss,
                        icon: const Icon(Icons.close, color: Color(0xfffecaca)),
                      ),
                    ],
                  ),
                ),
              if (state.mode == 'documents' && user == null)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 14,
                    vertical: 10,
                  ),
                  decoration: BoxDecoration(
                    color: const Color(0x1f00bcd4),
                    border: Border(
                      bottom: BorderSide(
                        color: const Color(0xff00bcd4).withValues(alpha: .3),
                      ),
                    ),
                  ),
                  child: Row(
                    children: [
                      const Expanded(
                        child: Text(
                          'Sign in to upload, manage, and chat with private documents.',
                          style: TextStyle(color: Color(0xffcffafe), fontSize: 13),
                        ),
                      ),
                      const SizedBox(width: 8),
                      FilledButton(
                        onPressed: () => context.push('/login?next=/chitti'),
                        style: FilledButton.styleFrom(
                          minimumSize: const Size(72, 36),
                          padding: const EdgeInsets.symmetric(
                            horizontal: 14,
                            vertical: 6,
                          ),
                        ),
                        child: const Text('Log in'),
                      ),
                    ],
                  ),
                ),
              if (state.showDocuments && user != null)
                Container(
                  constraints: const BoxConstraints(maxHeight: 240),
                  decoration: BoxDecoration(
                    color: const Color(0xf50a0f1c),
                    border: Border(
                      bottom: BorderSide(
                        color: const Color(0xff00bcd4).withValues(alpha: .35),
                      ),
                    ),
                  ),
                  child: Column(
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Padding(
                              padding: const EdgeInsets.only(left: 16),
                              child: Text(
                                'Your Documents (${state.selected.length}/${state.maxDocs} selected)',
                                style: const TextStyle(
                                  color: Color(0xff00e5ff),
                                  fontWeight: FontWeight.w600,
                                  fontSize: 13,
                                ),
                              ),
                            ),
                          ),
                          TextButton(
                            onPressed: state.uploading ? null : pick,
                            child: const Text('+ Upload'),
                          ),
                          IconButton(
                            tooltip: 'Refresh documents',
                            onPressed: control.refreshDocuments,
                            icon: const Icon(Icons.refresh, color: cyan),
                          ),
                        ],
                      ),
                      if (state.documents.isEmpty)
                        Padding(
                          padding: const EdgeInsets.all(16),
                          child: Text(
                            state.documentsUnavailable
                                ? 'Private document uploads are unavailable on the cloud deployment. General and Digital Library modes remain online.'
                                : 'No documents uploaded yet.',
                            style: const TextStyle(color: Color(0xff94a3b8)),
                            textAlign: TextAlign.center,
                          ),
                        ),
                      Flexible(
                        child: ListView.builder(
                          shrinkWrap: true,
                          itemCount: state.documents.length,
                          itemBuilder: (context, i) {
                            final doc = state.documents[i] as Map;
                            final id = doc['id'] as String;
                            return ListTile(
                              leading: Checkbox(
                                value: state.selected.contains(id),
                                onChanged:
                                    !state.busy &&
                                        (doc['status'] == 'ready' ||
                                            state.selected.contains(id))
                                    ? (_) => control.select(id)
                                    : null,
                              ),
                              title: Text(
                                doc['filename'].toString(),
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  color: Color(0xffe0f7fa),
                                ),
                              ),
                              subtitle: Text(
                                '${doc['status']} • ${doc['progress_percent']}%',
                                style: const TextStyle(
                                  color: Color(0xff94a3b8),
                                ),
                              ),
                              trailing: IconButton(
                                tooltip: 'Delete ${doc['filename']}',
                                onPressed: state.busy
                                    ? null
                                    : () async {
                                        final confirmed =
                                            await showDialog<bool>(
                                              context: context,
                                              builder: (ctx) => AlertDialog(
                                                title: const Text(
                                                  'Delete document?',
                                                ),
                                                content: Text(
                                                  'Permanently delete ${doc['filename']} and its indexed content?',
                                                ),
                                                actions: [
                                                  TextButton(
                                                    onPressed: () =>
                                                        Navigator.pop(
                                                          ctx,
                                                          false,
                                                        ),
                                                    child: const Text('Cancel'),
                                                  ),
                                                  TextButton(
                                                    onPressed: () =>
                                                        Navigator.pop(
                                                          ctx,
                                                          true,
                                                        ),
                                                    child: const Text('Delete'),
                                                  ),
                                                ],
                                              ),
                                            );
                                        if (confirmed == true) {
                                          control.delete(id);
                                        }
                                      },
                                icon: const Icon(
                                  Icons.delete_outline,
                                  color: Color(0xff94a3b8),
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                    ],
                  ),
                ),
              if (state.uploading)
                Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(
                    children: [
                      Expanded(
                        child: LinearProgressIndicator(value: state.progress),
                      ),
                      Text(' ${(state.progress * 100).round()}%'),
                      IconButton(
                        tooltip: 'Cancel upload',
                        onPressed: control.cancelUpload,
                        icon: const Icon(Icons.close),
                      ),
                    ],
                  ),
                ),
              if (state.selected.isNotEmpty)
                SizedBox(
                  height: 44,
                  child: ListView(
                    scrollDirection: Axis.horizontal,
                    padding: const EdgeInsets.symmetric(horizontal: 10),
                    children: [
                      for (final doc in state.documents.where(
                        (d) => state.selected.contains(d['id']),
                      ))
                        Padding(
                          padding: const EdgeInsets.only(right: 8),
                          child: InputChip(
                            label: Text(doc['filename'].toString()),
                            onDeleted: state.busy
                                ? null
                                : () => control.select(doc['id'] as String),
                          ),
                        ),
                    ],
                  ),
                ),
              Expanded(
                child: ListView.builder(
                  controller: scroll,
                  padding: const EdgeInsets.all(14),
                  itemCount: state.messages.length,
                  itemBuilder: (context, i) {
                    final message = state.messages[i];
                    final bot = message.role == 'assistant';
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 16),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        mainAxisAlignment: bot
                            ? MainAxisAlignment.start
                            : MainAxisAlignment.end,
                        children: [
                          if (bot) ...[
                            Container(
                              width: 32,
                              height: 32,
                              margin: const EdgeInsets.only(right: 10),
                              decoration: const BoxDecoration(
                                shape: BoxShape.circle,
                                gradient: LinearGradient(
                                  colors: [
                                    Color(0xff00bcd4),
                                    Color(0xff00e5ff),
                                  ],
                                ),
                              ),
                              child: const Icon(
                                Icons.smart_toy_outlined,
                                color: Color(0xff0a0f1c),
                                size: 17,
                              ),
                            ),
                          ],
                          Flexible(
                            child: Column(
                              crossAxisAlignment: bot
                                  ? CrossAxisAlignment.start
                                  : CrossAxisAlignment.end,
                              children: [
                                Container(
                                  padding: const EdgeInsets.all(13),
                                  constraints: BoxConstraints(
                                    maxWidth:
                                        MediaQuery.sizeOf(context).width * .78,
                                  ),
                                  decoration: BoxDecoration(
                                    gradient: LinearGradient(
                                      colors: bot
                                          ? [
                                              const Color(0xff1a1a2e),
                                              const Color(0xff16213e),
                                            ]
                                          : [
                                              const Color(0xff00bcd4),
                                              const Color(0xff00e5ff),
                                            ],
                                    ),
                                    border: bot
                                        ? Border.all(
                                            color: const Color(
                                              0xff00bcd4,
                                            ).withValues(alpha: .25),
                                          )
                                        : null,
                                    borderRadius: BorderRadius.only(
                                      topLeft: const Radius.circular(18),
                                      topRight: const Radius.circular(18),
                                      bottomLeft: Radius.circular(bot ? 6 : 18),
                                      bottomRight: Radius.circular(bot ? 18 : 6),
                                    ),
                                  ),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      if (message.text.isEmpty &&
                                          state.busy &&
                                          i == state.messages.length - 1)
                                        const LinearProgressIndicator()
                                      else
                                        MarkdownBody(
                                          data: message.text,
                                          selectable: true,
                                          styleSheet: MarkdownStyleSheet(
                                            p: TextStyle(
                                              color: bot
                                                  ? const Color(0xffe0f7fa)
                                                  : const Color(0xff0a0f1c),
                                              height: 1.45,
                                            ),
                                            code: const TextStyle(
                                              fontFamily: 'monospace',
                                              color: paleCyan,
                                            ),
                                          ),
                                          onTapLink: (text, href, title) {
                                            if (href != null) {
                                              openResource(
                                                context,
                                                href,
                                                text,
                                                external: true,
                                              );
                                            }
                                          },
                                        ),
                                      if (message.stopped)
                                        const Padding(
                                          padding: EdgeInsets.only(top: 6),
                                          child: Text(
                                            'Generation stopped',
                                            style: TextStyle(color: paleCyan),
                                          ),
                                        ),
                                      if (message.failed && !state.busy)
                                        TextButton(
                                          onPressed: control.retry,
                                          child: const Text('Retry response'),
                                        ),
                                      for (
                                        var j = 0;
                                        j < message.citations.length;
                                        j++
                                      )
                                        ExpansionTile(
                                          tilePadding: EdgeInsets.zero,
                                          title: Text(
                                            '[S${j + 1}] ${message.citations[j]['document_name']}',
                                            style: const TextStyle(
                                              fontSize: 13,
                                              color: cyan,
                                            ),
                                          ),
                                          subtitle: Text(
                                            message
                                                .citations[j]['locator_label']
                                                .toString(),
                                          ),
                                          children: [
                                            SelectableText(
                                              message.citations[j]['excerpt']
                                                  .toString(),
                                            ),
                                          ],
                                        ),
                                    ],
                                  ),
                                ),
                                if (message.timestamp != null)
                                  Padding(
                                    padding: const EdgeInsets.only(
                                      top: 5,
                                      left: 4,
                                      right: 4,
                                    ),
                                    child: Text(
                                      TimeOfDay.fromDateTime(
                                        message.timestamp!,
                                      ).format(context),
                                      style: const TextStyle(
                                        fontSize: 11,
                                        color: Color(0xff00bcd4),
                                      ),
                                    ),
                                  ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    );
                  },
                ),
              ),
              Container(
                padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
                decoration: const BoxDecoration(
                  color: Color(0xff0a0f1c),
                  border: Border(
                    top: BorderSide(color: Color(0xff00bcd4), width: 2),
                  ),
                ),
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 6,
                  ),
                  decoration: BoxDecoration(
                    color: const Color(0xcc1a1a2e),
                    borderRadius: BorderRadius.circular(24),
                    border: Border.all(
                      color: const Color(0xff00bcd4).withValues(alpha: .35),
                      width: 1.5,
                    ),
                  ),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      IconButton(
                        tooltip: 'Attach document',
                        onPressed: state.uploading || state.busy ? null : pick,
                        style: IconButton.styleFrom(
                          backgroundColor: const Color(0x1f00bcd4),
                          foregroundColor: const Color(0xff00e5ff),
                        ),
                        icon: const Icon(Icons.attach_file, size: 20),
                      ),
                      Expanded(
                        child: TextField(
                          controller: input,
                          minLines: 1,
                          maxLines: 5,
                          maxLength: 4000,
                          style: const TextStyle(color: Color(0xffe0f7fa)),
                          decoration: const InputDecoration(
                            hintText: 'Type your message...',
                            hintStyle: TextStyle(color: Color(0xb300bcd4)),
                            counterText: '',
                            filled: false,
                            border: InputBorder.none,
                            enabledBorder: InputBorder.none,
                            focusedBorder: InputBorder.none,
                            contentPadding: EdgeInsets.symmetric(
                              horizontal: 10,
                              vertical: 10,
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(width: 6),
                      Container(
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          gradient: LinearGradient(
                            colors: state.busy
                                ? const [Color(0xffef4444), Color(0xfff87171)]
                                : const [Color(0xff00bcd4), Color(0xff00e5ff)],
                          ),
                        ),
                        child: IconButton(
                          tooltip: state.busy
                              ? 'Stop generation'
                              : 'Send message',
                          onPressed: state.busy
                              ? control.stop
                              : () {
                                  final text = input.text;
                                  if (text.trim().isEmpty) return;
                                  control.send(text);
                                  if (ref.read(chatProvider).busy) {
                                    input.clear();
                                  }
                                },
                          icon: Icon(
                            state.busy ? Icons.stop : Icons.send,
                            size: 20,
                            color: state.busy
                                ? Colors.white
                                : const Color(0xff0a0f1c),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _HeaderActionButton extends StatelessWidget {
  const _HeaderActionButton({
    required this.tooltip,
    required this.onPressed,
    required this.child,
    this.active = false,
  });
  final String tooltip;
  final VoidCallback onPressed;
  final Widget child;
  final bool active;
  @override
  Widget build(BuildContext context) => Tooltip(
    message: tooltip,
    child: InkWell(
      borderRadius: BorderRadius.circular(8),
      onTap: onPressed,
      child: Container(
        constraints: const BoxConstraints(minWidth: 36, minHeight: 36),
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(
          color: active ? const Color(0x4700bcd4) : const Color(0x1a00bcd4),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: active
                ? const Color(0xff00e5ff)
                : const Color(0xff00bcd4).withValues(alpha: .35),
          ),
        ),
        alignment: Alignment.center,
        child: DefaultTextStyle(
          style: TextStyle(
            color: active ? const Color(0xffe0f7fa) : const Color(0xff00bcd4),
          ),
          child: IconTheme(
            data: IconThemeData(
              color: active ? const Color(0xffe0f7fa) : const Color(0xff00bcd4),
            ),
            child: child,
          ),
        ),
      ),
    ),
  );
}

class _ModeTab extends StatelessWidget {
  const _ModeTab({
    required this.label,
    required this.icon,
    required this.selected,
    required this.onTap,
  });
  final String label;
  final IconData icon;
  final bool selected;
  final VoidCallback? onTap;
  @override
  Widget build(BuildContext context) => InkWell(
    onTap: onTap,
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        border: Border(
          bottom: BorderSide(
            color: selected ? const Color(0xff00e5ff) : Colors.transparent,
            width: 3,
          ),
        ),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            icon,
            size: 16,
            color: selected
                ? const Color(0xff00e5ff)
                : const Color(0xff94a3b8),
          ),
          const SizedBox(width: 6),
          Text(
            label,
            style: TextStyle(
              color: selected
                  ? const Color(0xff00e5ff)
                  : const Color(0xff94a3b8),
              fontSize: 13,
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ),
    ),
  );
}
