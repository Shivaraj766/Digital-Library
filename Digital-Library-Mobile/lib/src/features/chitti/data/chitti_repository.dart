import 'dart:convert';

import 'package:dio/dio.dart';

import '../../../core/network/sse.dart';

class ChatEvent {
  const ChatEvent(this.type, this.payload);
  final String type;
  final Map<String, dynamic> payload;
}

class ChittiRepository {
  ChittiRepository(this.dio);
  final Dio dio;
  Future<Map<String, dynamic>> health() async =>
      (await dio.get<Map<String, dynamic>>('/api/chitti/health')).data!;
  Future<Map<String, dynamic>> documents() async =>
      (await dio.get<Map<String, dynamic>>('/api/chitti/documents')).data!;
  Future<void> deleteDocument(String id) async {
    await dio.delete('/api/chitti/documents/${Uri.encodeComponent(id)}');
  }

  Future<Map<String, dynamic>> upload(
    String path,
    String filename,
    String conversation,
    CancelToken cancel,
    void Function(int, int) progress,
  ) async {
    final form = FormData.fromMap({
      'file': await MultipartFile.fromFile(path, filename: filename),
      'conversation_id': conversation,
    });
    return (await dio.post<Map<String, dynamic>>(
      '/api/chitti/documents/upload',
      data: form,
      cancelToken: cancel,
      onSendProgress: progress,
    )).data!;
  }

  Stream<ChatEvent> chat(Map<String, dynamic> body, CancelToken cancel) async* {
    final Response<ResponseBody> response;
    try {
      response = await dio.post<ResponseBody>(
        '/api/chitti/chat/stream',
        data: body,
        options: Options(
          responseType: ResponseType.stream,
          headers: {'Accept': 'text/event-stream'},
        ),
        cancelToken: cancel,
      );
    } on DioException catch (e) {
      final raw = e.response?.data;
      if (raw is ResponseBody) {
        final decoded = await _readStreamError(raw);
        if (decoded != null) {
          throw DioException(
            requestOptions: e.requestOptions,
            response: Response(
              requestOptions: e.requestOptions,
              statusCode: e.response?.statusCode,
              headers: e.response?.headers,
              data: decoded,
            ),
            type: e.type,
            error: e.error,
          );
        }
      }
      rethrow;
    }
    if (!(response.headers.value('content-type') ?? '').contains(
      'text/event-stream',
    )) {
      throw const FormatException('Expected event stream');
    }
    var terminal = false;
    await for (final event in parseSse(response.data!.stream)) {
      if (!['token', 'citation', 'done', 'error'].contains(event.event)) {
        continue;
      }
      final payload = jsonDecode(event.data);
      if (payload is! Map<String, dynamic>) {
        throw const FormatException('Invalid stream event');
      }
      if (event.event == 'done' || event.event == 'error') terminal = true;
      yield ChatEvent(event.event, payload);
      if (terminal) break;
    }
    if (!terminal) {
      throw const FormatException('Response ended before completion');
    }
  }

  Future<Map<String, dynamic>?> _readStreamError(ResponseBody body) async {
    try {
      final bytes = <int>[];
      await for (final chunk in body.stream) {
        bytes.addAll(chunk);
        if (bytes.length > 32768) break;
      }
      final decoded = jsonDecode(utf8.decode(bytes, allowMalformed: true));
      return decoded is Map<String, dynamic> ? decoded : null;
    } catch (_) {
      return null;
    }
  }
}
