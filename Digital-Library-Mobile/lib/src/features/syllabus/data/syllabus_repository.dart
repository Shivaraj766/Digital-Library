import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../shared/providers/services.dart';

class SyllabusRepository {
  SyllabusRepository(this.dio);
  final Dio dio;
  final _cache = <String, ({DateTime expires, Map<String, dynamic> value})>{};
  final _pending = <String, Future<Map<String, dynamic>>>{};
  Future<Map<String, dynamic>> get(Uri selection) {
    final key = selection.query;
    final cached = _cache[key];
    if (cached != null && cached.expires.isAfter(DateTime.now())) {
      return Future.value(cached.value);
    }
    return _pending.putIfAbsent(key, () async {
      try {
        final response = await dio.get<Map<String, dynamic>>(
          '/api/syllabus',
          queryParameters: selection.queryParameters,
        );
        final data = response.data!;
        _cache[key] = (
          expires: DateTime.now().add(const Duration(minutes: 5)),
          value: data,
        );
        return data;
      } finally {
        _pending.remove(key);
      }
    });
  }

  void invalidate(Uri selection) => _cache.remove(selection.query);
}

final syllabusRepositoryProvider = Provider(
  (ref) => SyllabusRepository(ref.watch(apiProvider).dio),
);
final syllabusProvider = FutureProvider.autoDispose
    .family<Map<String, dynamic>, String>(
      (ref, query) =>
          ref.watch(syllabusRepositoryProvider).get(Uri(query: query)),
    );
final subjectCatalogProvider = FutureProvider.autoDispose
    .family<List<dynamic>, String>((ref, university) async {
      final result = await ref
          .watch(apiProvider)
          .dio
          .get<Map<String, dynamic>>(
            '/api/subjects',
            queryParameters: {'university': university},
          );
      return result.data!['subjects'] as List<dynamic>;
    });
