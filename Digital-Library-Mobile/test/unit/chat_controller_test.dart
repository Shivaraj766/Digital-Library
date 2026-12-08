import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import 'package:digital_library/src/features/chitti/application/chat_controller.dart';
import 'package:digital_library/src/features/chitti/data/chitti_repository.dart';
import 'package:digital_library/src/shared/providers/services.dart';

// Synthetic transport fixtures only. These do not establish live isolation.
class FakeChitti extends ChittiRepository {
  FakeChitti() : super(Dio());
  bool waitForCancel = false;
  int chatCalls = 0, uploadCalls = 0;
  Map<String, dynamic>? body;
  @override
  Future<Map<String, dynamic>> documents() async => {
    'documents': [
      {
        'id': 'fixture-a',
        'filename': 'Synthetic fixture.txt',
        'status': 'ready',
      },
    ],
    'max_documents_per_conversation': 1,
    'max_upload_bytes': 1024,
  };
  @override
  Stream<ChatEvent> chat(
    Map<String, dynamic> payload,
    CancelToken cancel,
  ) async* {
    chatCalls++;
    body = payload;
    yield const ChatEvent('token', {'text': 'Synthetic answer'});
    if (waitForCancel) {
      await cancel.whenCancel;
      throw DioException(
        requestOptions: RequestOptions(),
        type: DioExceptionType.cancel,
      );
    }
    yield const ChatEvent('citation', {
      'citations': [
        {
          'document_name': 'Synthetic fixture.txt',
          'locator_label': 'Section 1',
          'excerpt': 'Synthetic fixture',
        },
      ],
    });
    yield const ChatEvent('done', {});
  }

  @override
  Future<Map<String, dynamic>> upload(
    String path,
    String filename,
    String conversation,
    CancelToken cancel,
    void Function(int, int) progress,
  ) async {
    uploadCalls++;
    return {};
  }
}

User fixtureUser(String id) => User(
  id: id,
  appMetadata: {},
  userMetadata: {},
  aud: 'authenticated',
  createdAt: '2026-01-01T00:00:00Z',
);
void main() {
  test('anonymous document chat is blocked before network', () async {
    final repository = FakeChitti();
    final container = ProviderContainer(
      overrides: [
        userProvider.overrideWithValue(null),
        chittiRepositoryProvider.overrideWithValue(repository),
      ],
    );
    addTearDown(container.dispose);
    final controller = container.read(chatProvider.notifier);
    controller.mode('documents');
    await controller.send('Synthetic question');
    expect(repository.chatCalls, 0);
    expect(container.read(chatProvider).error, contains('Log in'));
  });
  test(
    'document limit and citation metadata survive a completed chat',
    () async {
      final repository = FakeChitti();
      final container = ProviderContainer(
        overrides: [
          userProvider.overrideWithValue(fixtureUser('fixture-user-a')),
          chittiRepositoryProvider.overrideWithValue(repository),
        ],
      );
      addTearDown(container.dispose);
      final controller = container.read(chatProvider.notifier);
      await controller.refreshDocuments();
      controller.select('fixture-a');
      controller.select('fixture-b');
      expect(container.read(chatProvider).selected, ['fixture-a']);
      await controller.send('Synthetic question');
      expect(repository.body!['document_ids'], ['fixture-a']);
      expect(
        container
            .read(chatProvider)
            .messages
            .last
            .citations
            .single['locator_label'],
        'Section 1',
      );
      expect(container.read(chatProvider).busy, false);
      await controller.upload('/not-read', 'oversized.txt', 2048);
      expect(repository.uploadCalls, 0);
    },
  );
  test('stop cancels transport and preserves partial text', () async {
    final repository = FakeChitti()..waitForCancel = true;
    final container = ProviderContainer(
      overrides: [
        userProvider.overrideWithValue(null),
        chittiRepositoryProvider.overrideWithValue(repository),
      ],
    );
    addTearDown(container.dispose);
    final controller = container.read(chatProvider.notifier);
    final sending = controller.send('Synthetic question');
    await Future<void>.delayed(Duration.zero);
    controller.stop();
    await sending;
    expect(container.read(chatProvider).messages.last.text, 'Synthetic answer');
    expect(container.read(chatProvider).messages.last.stopped, true);
    expect(container.read(chatProvider).busy, false);
  });
  test(
    'changing accounts clears prior private messages and documents',
    () async {
      final repository = FakeChitti();
      final container = ProviderContainer(
        overrides: [
          userProvider.overrideWithValue(fixtureUser('fixture-user-a')),
          chittiRepositoryProvider.overrideWithValue(repository),
        ],
      );
      addTearDown(container.dispose);
      final subscription = container.listen(chatProvider, (_, _) {});
      addTearDown(subscription.close);
      final controller = container.read(chatProvider.notifier);
      await controller.refreshDocuments();
      controller.select('fixture-a');
      await controller.send('Synthetic private question');
      container.updateOverrides([
        userProvider.overrideWithValue(fixtureUser('fixture-user-b')),
        chittiRepositoryProvider.overrideWithValue(repository),
      ]);
      await container.pump();
      expect(container.read(chatProvider).selected, isEmpty);
      expect(container.read(chatProvider).documents, isEmpty);
      expect(container.read(chatProvider).messages.length, 1);
    },
  );
  test('library mode sends library payload and retry resends last prompt', () async {
    final repository = FakeChitti();
    final container = ProviderContainer(
      overrides: [
        userProvider.overrideWithValue(null),
        chittiRepositoryProvider.overrideWithValue(repository),
      ],
    );
    addTearDown(container.dispose);
    final controller = container.read(chatProvider.notifier);
    controller.mode('library');
    await controller.send('Explain R23 CSE subjects');
    expect(repository.body!['mode'], 'library');
    expect(repository.body!['document_ids'], isEmpty);
    expect(repository.chatCalls, 1);
    controller.retry();
    await Future<void>.delayed(Duration.zero);
    expect(repository.chatCalls, 2);
  });
  test('logout clears prior private messages, documents, and conversation id', () async {
    final repository = FakeChitti();
    final container = ProviderContainer(
      overrides: [
        userProvider.overrideWithValue(fixtureUser('fixture-user-a')),
        chittiRepositoryProvider.overrideWithValue(repository),
      ],
    );
    addTearDown(container.dispose);
    final subscription = container.listen(chatProvider, (_, _) {});
    addTearDown(subscription.close);
    final controller = container.read(chatProvider.notifier);
    final initialConversation = controller.conversation;
    await controller.refreshDocuments();
    controller.select('fixture-a');
    await controller.send('Private question');
    container.updateOverrides([
      userProvider.overrideWithValue(null),
      chittiRepositoryProvider.overrideWithValue(repository),
    ]);
    await container.pump();
    expect(container.read(chatProvider).selected, isEmpty);
    expect(container.read(chatProvider).documents, isEmpty);
    expect(container.read(chatProvider).messages.length, 1);
    expect(container.read(chatProvider).mode, 'general');
    expect(container.read(chatProvider).showDocuments, false);
    expect(
      container.read(chatProvider.notifier).conversation,
      isNot(initialConversation),
    );
  });
  test(
    'refresh stays quiet on 503 documents outage while reporting explicit refresh',
    () async {
      final repository = _UnavailableDocsChitti();
      final container = ProviderContainer(
        overrides: [
          userProvider.overrideWithValue(fixtureUser('fixture-user-a')),
          chittiRepositoryProvider.overrideWithValue(repository),
        ],
      );
      addTearDown(container.dispose);
      final controller = container.read(chatProvider.notifier);
      await controller.refresh();
      expect(container.read(chatProvider).online, true);
      expect(container.read(chatProvider).documentsUnavailable, true);
      expect(container.read(chatProvider).error, isNull);

      await controller.refreshDocuments();
      expect(container.read(chatProvider).error, contains('Digital Library'));
    },
  );
}

class _UnavailableDocsChitti extends FakeChitti {
  @override
  Future<Map<String, dynamic>> health() async => {'backendReady': true};

  @override
  Future<Map<String, dynamic>> documents() async {
    final req = RequestOptions(path: '/api/chitti/documents');
    throw DioException(
      requestOptions: req,
      response: Response(
        requestOptions: req,
        statusCode: 503,
        data: {
          'error': {
            'code': 'backend_unavailable',
            'message': 'Chitti AI backend is currently unreachable.',
          },
        },
      ),
    );
  }
}
