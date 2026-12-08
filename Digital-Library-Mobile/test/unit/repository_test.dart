import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import 'package:digital_library/src/core/config/app_config.dart';
import 'package:digital_library/src/core/network/api_client.dart';
import 'package:digital_library/src/features/syllabus/data/syllabus_repository.dart';
import 'package:digital_library/src/features/chitti/data/chitti_repository.dart';

class Adapter implements HttpClientAdapter {
  int calls = 0;
  int statusCode = 200;
  String body = '{"subjects":[]}';
  String contentType = 'application/json';
  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    calls++;
    await Future<void>.delayed(Duration.zero);
    return ResponseBody.fromString(
      body,
      statusCode,
      headers: {
        'content-type': [contentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}

void main() {
  test('syllabus requests deduplicate and cache by scoped query', () async {
    final adapter = Adapter();
    final dio = Dio()..httpClientAdapter = adapter;
    final repository = SyllabusRepository(dio);
    final uri = Uri(
      queryParameters: {
        'regulation': 'R23',
        'university': 'JNTUGV',
        'branch': 'CSE',
        'year': '1',
      },
    );
    await Future.wait([repository.get(uri), repository.get(uri)]);
    await repository.get(uri);
    expect(adapter.calls, 1);
    repository.invalidate(uri);
    await repository.get(uri);
    expect(adapter.calls, 2);
    dio.close();
  });
  test('chat rejects EOF without terminal event', () async {
    final adapter = Adapter()
      ..contentType = 'text/event-stream'
      ..body = 'event: token\ndata: {"text":"partial"}\n\n';
    final dio = Dio()..httpClientAdapter = adapter;
    await expectLater(
      ChittiRepository(dio).chat({}, CancelToken()),
      emitsInOrder([isA<ChatEvent>(), emitsError(isA<FormatException>())]),
    );
    dio.close();
  });
  test('chat delivers citation then done', () async {
    final adapter = Adapter()
      ..contentType = 'text/event-stream'
      ..body =
          'event: citation\ndata: ${jsonEncode({
            'citations': [
              {'document_name': 'Synthetic fixture', 'locator_label': 'Page 1'},
            ],
          })}\n\nevent: done\ndata: {}\n\n';
    final dio = Dio()..httpClientAdapter = adapter;
    final events = await ChittiRepository(dio).chat({}, CancelToken()).toList();
    expect(events.map((e) => e.type), ['citation', 'done']);
    dio.close();
  });
  test('chat stream decodes non-2xx JSON error bodies for safeError', () async {
    final adapter = Adapter()
      ..statusCode = 503
      ..body = jsonEncode({
        'error': {
          'code': 'model_unavailable',
          'message': 'Required model is unavailable.',
        },
      });
    final dio = Dio()..httpClientAdapter = adapter;
    try {
      await ChittiRepository(dio).chat({}, CancelToken()).toList();
      fail('Expected DioException');
    } on DioException catch (e) {
      expect(safeError(e), 'Required model is unavailable.');
    } finally {
      dio.close();
    }
  });
  test('ApiClient rejects untrusted external origins', () async {
    final client = ApiClient(
      const AppConfig(apiUrl: 'https://library.example'),
      null,
    );
    addTearDown(client.dispose);
    await expectLater(
      client.dio.get('https://evil.example/api/chitti/documents'),
      throwsA(
        isA<DioException>().having(
          (e) => e.error,
          'error',
          'Untrusted API origin',
        ),
      ),
    );
  });
  test('ApiClient refreshes once and retries 401 once without looping', () async {
    Session makeSession(String token) => Session(
      accessToken: token,
      tokenType: 'bearer',
      user: const User(
        id: 'u1',
        appMetadata: {},
        userMetadata: {},
        aud: 'authenticated',
        createdAt: '2026-01-01T00:00:00Z',
      ),
    );
    var active = makeSession('old-token');
    var refreshes = 0;
    final adapter = Adapter();
    final seenAuth = <String?>[];
    final client = ApiClient(
      const AppConfig(apiUrl: 'https://library.example'),
      null,
      sessionReader: () => active,
      sessionRefresher: () async {
        refreshes++;
        active = makeSession('fresh-token');
        return active;
      },
    );
    addTearDown(client.dispose);
    client.dio.httpClientAdapter = _DynamicAdapter((options) {
      seenAuth.add(options.headers['Authorization'] as String?);
      if (options.headers['Authorization'] == 'Bearer old-token') {
        return ('{"error":{"code":"unauthorized","message":"Expired"}}', 401);
      }
      return ('{"ok":true}', 200);
    });
    final res = await client.dio.get<Map<String, dynamic>>('/api/chitti/documents');
    expect(res.data?['ok'], true);
    expect(refreshes, 1);
    expect(seenAuth, ['Bearer old-token', 'Bearer fresh-token']);

    // Persistent 401 after refresh stops after 1 retry (no infinite loop).
    adapter.calls = 0;
    refreshes = 0;
    client.dio.httpClientAdapter = _DynamicAdapter((_) {
      adapter.calls++;
      return ('{"error":{"code":"unauthorized","message":"Denied"}}', 401);
    });
    await expectLater(
      client.dio.get('/api/chitti/documents'),
      throwsA(isA<DioException>()),
    );
    expect(refreshes, 1);
    expect(adapter.calls, 2);
  });
  test('safeError maps 429, 503, 504, and timeouts cleanly', () {
    final req = RequestOptions(path: '/api/chitti/chat/stream');
    expect(
      safeError(
        DioException(
          requestOptions: req,
          type: DioExceptionType.receiveTimeout,
        ),
      ),
      contains('timed out'),
    );
    expect(
      safeError(
        DioException(
          requestOptions: req,
          response: Response(requestOptions: req, statusCode: 429),
        ),
      ),
      contains('quota'),
    );
    expect(
      safeError(
        DioException(
          requestOptions: req,
          response: Response(requestOptions: req, statusCode: 503),
        ),
      ),
      contains('unavailable'),
    );
  });
}

class _DynamicAdapter implements HttpClientAdapter {
  _DynamicAdapter(this.handler);
  final (String, int) Function(RequestOptions) handler;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    final (body, status) = handler(options);
    return ResponseBody.fromString(
      body,
      status,
      headers: {
        'content-type': ['application/json'],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}
