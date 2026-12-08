import 'dart:async';

import 'package:dio/dio.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../config/app_config.dart';

typedef SessionReader = Session? Function();
typedef SessionRefresher = Future<Session?> Function();

class ApiClient {
  ApiClient(
    AppConfig config,
    SupabaseClient? supabase, {
    SessionReader? sessionReader,
    SessionRefresher? sessionRefresher,
  }) : _readSession = sessionReader ?? (() => supabase?.auth.currentSession),
       _refreshSessionCallback =
           sessionRefresher ??
           (() async => supabase == null
               ? null
               : (await supabase.auth.refreshSession()).session),
       dio = Dio(
         BaseOptions(
           baseUrl: config.apiUrl,
           connectTimeout: const Duration(seconds: 15),
           receiveTimeout: const Duration(seconds: 180),
           sendTimeout: const Duration(seconds: 60),
           followRedirects: false,
         ),
       ) {
    final allowedOrigin = Uri.parse(config.apiUrl).origin;
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          // This client is only for our Next.js origin. External files use a separate client.
          if (Uri.parse(options.uri.origin).origin != allowedOrigin) {
            handler.reject(
              DioException(
                requestOptions: options,
                error: 'Untrusted API origin',
              ),
            );
            return;
          }
          try {
            var session = _readSession();
            if (session != null && _shouldRefresh(session)) {
              session = await _refreshSingleFlight();
            }
            if (session != null && session.accessToken.isNotEmpty) {
              options.headers['Authorization'] =
                  'Bearer ${session.accessToken}';
            }
            handler.next(options);
          } catch (_) {
            handler.reject(
              DioException(
                requestOptions: options,
                error: 'Please log in again.',
              ),
            );
          }
        },
        onError: (error, handler) async {
          final request = error.requestOptions;
          final alreadyRetried = request.extra['_authRetried'] == true;
          final hadAuth = request.headers.containsKey('Authorization');
          if (error.response?.statusCode == 401 &&
              !alreadyRetried &&
              hadAuth &&
              request.data is! FormData &&
              request.cancelToken?.isCancelled != true &&
              Uri.parse(request.uri.origin).origin == allowedOrigin) {
            try {
              final refreshed = await _refreshSingleFlight();
              if (refreshed != null && refreshed.accessToken.isNotEmpty) {
                request.extra['_authRetried'] = true;
                request.headers['Authorization'] =
                    'Bearer ${refreshed.accessToken}';
                final response = await dio.fetch<dynamic>(request);
                handler.resolve(response);
                return;
              }
            } catch (_) {
              // Fall through to the original 401 error so callers prompt login without looping.
            }
          }
          handler.next(error);
        },
      ),
    );
  }

  final Dio dio;
  final SessionReader _readSession;
  final SessionRefresher _refreshSessionCallback;
  Future<Session?>? _inFlightRefresh;

  static bool _shouldRefresh(Session session) {
    if (session.isExpired) return true;
    final expiresAt = session.expiresAt;
    if (expiresAt == null) return false;
    final expiry = DateTime.fromMillisecondsSinceEpoch(expiresAt * 1000);
    return expiry.isBefore(DateTime.now().add(const Duration(seconds: 30)));
  }

  Future<Session?> _refreshSingleFlight() {
    final active = _inFlightRefresh;
    if (active != null) return active;
    final completer = Completer<Session?>();
    _inFlightRefresh = completer.future;
    () async {
      try {
        completer.complete(await _refreshSessionCallback());
      } catch (error, stackTrace) {
        completer.completeError(error, stackTrace);
      } finally {
        if (identical(_inFlightRefresh, completer.future)) {
          _inFlightRefresh = null;
        }
      }
    }();
    return completer.future;
  }

  void dispose() => dio.close(force: true);
}

bool isBackendUnavailableError(Object error) {
  if (error is! DioException) return false;
  final status = error.response?.statusCode;
  final data = error.response?.data;
  if (data is Map &&
      data['error'] is Map &&
      data['error']['code'] == 'backend_unavailable') {
    return true;
  }
  return status == 503;
}

String safeError(Object error) {
  if (error is DioException) {
    if (CancelToken.isCancel(error)) return 'Request cancelled.';
    final data = error.response?.data;
    if (data is Map &&
        data['error'] is Map &&
        data['error']['message'] is String) {
      return data['error']['message'] as String;
    }
    if (error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.receiveTimeout ||
        error.type == DioExceptionType.sendTimeout) {
      return 'Request timed out while waiting for the server. Please try again.';
    }
    final status = error.response?.statusCode;
    if (status == 401) return 'Please log in again.';
    if (status == 429) {
      return 'Chitti is busy or daily quota was reached. Please try again shortly.';
    }
    if (status == 503 || status == 504) {
      return 'The service is temporarily unavailable or waking up. Please try again shortly.';
    }
    return 'Unable to connect. Check your connection and try again.';
  }
  return 'Unable to complete this request. Please try again.';
}
