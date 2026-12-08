import 'dart:math';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../shared/providers/services.dart';
import '../../../core/network/api_client.dart';
import '../data/chitti_repository.dart';

class ChatMessage {
  const ChatMessage(
    this.role,
    this.text, {
    this.citations = const [],
    this.failed = false,
    this.stopped = false,
    this.timestamp,
  });
  final String role, text;
  final List<dynamic> citations;
  final bool failed, stopped;
  final DateTime? timestamp;
}

class ChatState {
  const ChatState({
    this.mode = 'general',
    this.messages = const [],
    this.documents = const [],
    this.selected = const [],
    this.busy = false,
    this.uploading = false,
    this.documentsUnavailable = false,
    this.progress = 0,
    this.maxDocs = 5,
    this.maxBytes = 10485760,
    this.error,
    this.online,
    this.showDocuments = false,
  });
  final String mode;
  final List<ChatMessage> messages;
  final List<dynamic> documents;
  final List<String> selected;
  final bool busy, uploading, showDocuments, documentsUnavailable;
  final bool? online;
  final double progress;
  final int maxDocs, maxBytes;
  final String? error;
  ChatState copy({
    String? mode,
    List<ChatMessage>? messages,
    List<dynamic>? documents,
    List<String>? selected,
    bool? busy,
    bool? uploading,
    bool? documentsUnavailable,
    double? progress,
    int? maxDocs,
    int? maxBytes,
    String? error,
    bool clearError = false,
    bool? online,
    bool? showDocuments,
  }) => ChatState(
    mode: mode ?? this.mode,
    messages: messages ?? this.messages,
    documents: documents ?? this.documents,
    selected: selected ?? this.selected,
    busy: busy ?? this.busy,
    uploading: uploading ?? this.uploading,
    documentsUnavailable: documentsUnavailable ?? this.documentsUnavailable,
    progress: progress ?? this.progress,
    maxDocs: maxDocs ?? this.maxDocs,
    maxBytes: maxBytes ?? this.maxBytes,
    error: clearError ? null : error ?? this.error,
    online: online ?? this.online,
    showDocuments: showDocuments ?? this.showDocuments,
  );
}

final nowProvider = Provider<DateTime Function()>((ref) => DateTime.now);
final chittiRepositoryProvider = Provider(
  (ref) => ChittiRepository(ref.watch(apiProvider).dio),
);
final chatProvider = NotifierProvider<ChatController, ChatState>(
  ChatController.new,
);

class ChatController extends Notifier<ChatState> {
  CancelToken? _generation, _upload;
  int _epoch = 0;
  bool _polling = false;
  late String conversation;
  @override
  ChatState build() {
    ref.watch(userProvider);
    final epoch = ++_epoch;
    _generation?.cancel();
    _upload?.cancel();
    conversation =
        'mobile-${DateTime.now().microsecondsSinceEpoch}-${Random.secure().nextInt(1 << 32)}';
    ref.onDispose(() {
      if (epoch == _epoch) {
        _epoch++;
        _generation?.cancel();
        _upload?.cancel();
      }
    });
    return ChatState(
      messages: [
        ChatMessage(
          'assistant',
          "Hello! I'm Chitti, your AI study assistant. Ask general questions, switch to Digital Library for syllabus help, or upload PDF/DOCX/TXT/PPTX files to chat with your documents.",
          timestamp: ref.read(nowProvider)(),
        ),
      ],
    );
  }

  ChittiRepository get repository => ref.read(chittiRepositoryProvider);
  void mode(String value) {
    if (!state.busy) state = state.copy(mode: value, clearError: true);
  }

  void dismiss() => state = state.copy(clearError: true);
  void report(String message) => state = state.copy(error: message);
  void togglePanel() => state = state.copy(showDocuments: !state.showDocuments);
  void select(String id) {
    if (state.busy) return;
    final selected = [...state.selected];
    if (selected.remove(id)) {
      state = state.copy(selected: selected);
      return;
    }
    if (selected.length >= state.maxDocs) {
      report('You can select up to ${state.maxDocs} documents.');
      return;
    }
    selected.add(id);
    state = state.copy(selected: selected, mode: 'documents', clearError: true);
  }

  Future<void> refresh() async {
    final epoch = _epoch;
    try {
      final health = await repository.health();
      if (epoch != _epoch) return;
      state = state.copy(online: health['backendReady'] == true);
      if (ref.read(userProvider) != null) {
        await refreshDocuments(quietOnUnavailable: true);
      }
    } catch (_) {
      if (epoch == _epoch) state = state.copy(online: false);
    }
  }

  Future<void> refreshDocuments({bool quietOnUnavailable = false}) async {
    if (_polling || ref.read(userProvider) == null) return;
    _polling = true;
    final epoch = _epoch;
    try {
      final data = await repository.documents();
      if (epoch != _epoch) return;
      final docs = data['documents'] as List;
      final ids = docs.map((d) => d['id']).toSet();
      state = state.copy(
        documents: docs,
        selected: state.selected.where(ids.contains).toList(),
        maxDocs: data['max_documents_per_conversation'] as int?,
        maxBytes: data['max_upload_bytes'] as int?,
        documentsUnavailable: false,
      );
    } catch (e) {
      if (epoch == _epoch) {
        final unavailable = isBackendUnavailableError(e);
        if (unavailable) {
          state = state.copy(documentsUnavailable: true);
        }
        if (!unavailable || !quietOnUnavailable) {
          report(
            unavailable
                ? 'Private document RAG is unavailable in the cloud backend. General and Digital Library modes remain online.'
                : safeError(e),
          );
        }
      }
    } finally {
      _polling = false;
    }
  }

  Future<void> delete(String id) async {
    final epoch = _epoch;
    try {
      await repository.deleteDocument(id);
      if (epoch != _epoch) return;
      state = state.copy(
        documents: state.documents.where((d) => d['id'] != id).toList(),
        selected: state.selected.where((d) => d != id).toList(),
      );
    } catch (e) {
      if (epoch == _epoch) report(safeError(e));
    }
  }

  Future<void> upload(String path, String filename, int bytes) async {
    if (state.uploading) return;
    if (ref.read(userProvider) == null) {
      report('Please log in before uploading documents.');
      return;
    }
    if (bytes > state.maxBytes) {
      report(
        'File exceeds the ${(state.maxBytes / 1048576).toStringAsFixed(0)} MB limit.',
      );
      return;
    }
    if (![
      'pdf',
      'docx',
      'txt',
      'pptx',
    ].contains(filename.split('.').last.toLowerCase())) {
      report('Choose a PDF, DOCX, TXT or PPTX document.');
      return;
    }
    final epoch = _epoch;
    final cancel = CancelToken();
    _upload = cancel;
    state = state.copy(
      uploading: true,
      progress: 0,
      mode: 'documents',
      showDocuments: true,
      clearError: true,
    );
    try {
      final doc = await repository.upload(
        path,
        filename,
        conversation,
        cancel,
        (sent, total) {
          if (epoch == _epoch) {
            state = state.copy(progress: total > 0 ? sent / total : 0);
          }
        },
      );
      if (epoch != _epoch) return;
      final id = doc['id'] as String;
      state = state.copy(
        documents: [doc, ...state.documents.where((d) => d['id'] != id)],
        selected:
            state.selected.contains(id) ||
                state.selected.length >= state.maxDocs
            ? state.selected
            : [...state.selected, id],
      );
    } catch (e) {
      if (epoch == _epoch) report(safeError(e));
    } finally {
      if (epoch == _epoch) {
        state = state.copy(uploading: false);
        _upload = null;
      }
    }
  }

  void cancelUpload() => _upload?.cancel();
  void stop() => _generation?.cancel();
  Future<void> send(String input) async {
    final text = input.trim();
    if (text.isEmpty || state.busy) return;
    if (text.length > 4000) {
      report('Messages must be at most 4000 characters.');
      return;
    }
    final mode = state.mode == 'general' && state.selected.isNotEmpty
        ? 'documents'
        : state.mode;
    if (mode == 'documents') {
      if (ref.read(userProvider) == null) {
        report('Log in to chat with private documents.');
        return;
      }
      if (state.selected.isEmpty) {
        report('Select at least one indexed document first.');
        return;
      }
      if (state.documents.any(
        (d) => state.selected.contains(d['id']) && d['status'] != 'ready',
      )) {
        report('Wait for selected documents to finish indexing.');
        return;
      }
    }
    final history = state.messages
        .skip(1)
        .where((m) => !m.failed && !m.stopped && m.text.isNotEmpty)
        .toList();
    final recent = history
        .skip(max(0, history.length - 8))
        .map(
          (m) => {
            'role': m.role,
            'content': m.text.substring(0, min(m.text.length, 1800)),
          },
        )
        .toList();
    final epoch = _epoch;
    final token = CancelToken();
    _generation = token;
    state = state.copy(
      busy: true,
      clearError: true,
      messages: [
        ...state.messages,
        ChatMessage('user', text, timestamp: ref.read(nowProvider)()),
        ChatMessage('assistant', '', timestamp: ref.read(nowProvider)()),
      ],
    );
    String answer = '';
    List<dynamic> citations = [];
    void update({bool failed = false, bool stopped = false}) {
      state = state.copy(
        messages: [
          ...state.messages.take(state.messages.length - 1),
          ChatMessage(
            'assistant',
            answer,
            citations: citations,
            failed: failed,
            stopped: stopped,
            timestamp: state.messages.last.timestamp,
          ),
        ],
      );
    }

    try {
      await for (final event in repository.chat({
        'message': text,
        'mode': mode,
        'document_ids': mode == 'documents' ? state.selected : [],
        'conversation_id': conversation,
        'history': recent,
      }, token)) {
        if (epoch != _epoch) return;
        switch (event.type) {
          case 'token':
            answer += event.payload['text'] as String;
            update();
          case 'citation':
            citations = event.payload['citations'] as List;
            update();
          case 'error':
            final error = event.payload['error'];
            report(
              error is Map ? error['message'].toString() : 'Streaming failed.',
            );
            update(failed: true);
          case 'done':
            update();
        }
      }
    } catch (e) {
      if (epoch != _epoch) return;
      final stopped = e is DioException && CancelToken.isCancel(e);
      if (!stopped) {
        report(
          e is FormatException
              ? 'Connection closed before the response completed.'
              : safeError(e),
        );
      }
      update(failed: !stopped, stopped: stopped);
    } finally {
      if (epoch == _epoch) {
        state = state.copy(busy: false);
        _generation = null;
      }
    }
  }

  void retry() {
    final users = state.messages.where((m) => m.role == 'user');
    if (users.isNotEmpty) send(users.last.text);
  }
}
