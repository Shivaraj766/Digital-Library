import 'package:dio/dio.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../config/app_config.dart';

class ApiClient {
  ApiClient(AppConfig config, SupabaseClient? supabase)
    : dio = Dio(
        BaseOptions(
          baseUrl: config.apiUrl,
          connectTimeout: const Duration(seconds: 15),
          receiveTimeout: const Duration(seconds: 150),
          sendTimeout: const Duration(seconds: 60),
          followRedirects: false,
        ),
      ) {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          // This client is only for our Next.js origin. External files use a separate client.
          if (Uri.parse(options.uri.origin).origin !=
              Uri.parse(config.apiUrl).origin) {
            handler.reject(
              DioException(
                requestOptions: options,
                error: 'Untrusted API origin',
              ),
            );
            return;
          }
          try {
            var session = supabase?.auth.currentSession;
            if (session?.isExpired == true) {
              session = (await supabase!.auth.refreshSession()).session;
            }
            if (session != null) {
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
      ),
    );
  }
  final Dio dio;
  void dispose() => dio.close(force: true);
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
    if (error.response?.statusCode == 401) return 'Please log in again.';
    if (error.response?.statusCode == 429) {
      return 'Chitti is busy. Please try again shortly.';
    }
    return 'Unable to connect. Check your connection and try again.';
  }
  return 'Unable to complete this request. Please try again.';
}
