import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:digital_library/src/core/config/app_config.dart';
import 'package:digital_library/src/core/network/api_client.dart';
import 'package:digital_library/src/features/chitti/application/chat_controller.dart';
import 'package:digital_library/src/features/syllabus/data/syllabus_repository.dart';
import 'package:digital_library/src/shared/providers/services.dart';

const _runLive = bool.fromEnvironment('RUN_LIVE');

// Live Flutter -> Next.js -> Chitti verification (local or production).
// Example:
// flutter test --dart-define=RUN_LIVE=true --dart-define-from-file=config/production.local.json test/live/live_chitti_test.dart
void main() {
  setUpAll(() {
    if (_runLive) {
      HttpOverrides.global = null;
    }
  });

  test(
    'live production catalog, Chitti health, general, library, and stream cancellation',
    () async {
      final envConfig = AppConfig.fromEnvironment();
      final apiBase =
          Platform.environment['LIVE_API_BASE_URL'] ?? envConfig.apiUrl;
      final testConfig = AppConfig(
        apiUrl: apiBase,
        supabaseUrl: envConfig.supabaseUrl,
        supabaseKey: envConfig.supabaseKey,
        environment: envConfig.environment,
      );
      testConfig.validate();

      final client = ApiClient(testConfig, null);
      addTearDown(client.dispose);

      // 1. Academic API health, syllabus, and subject catalog
      final healthResp = await client.dio.get<Map<String, dynamic>>('/api/health');
      expect(healthResp.statusCode, 200);
      expect(healthResp.data?['ok'], true);

      final syllabusRepo = SyllabusRepository(client.dio);
      final syllabus = await syllabusRepo.get(
        Uri(
          queryParameters: {
            'regulation': 'R23',
            'university': 'JNTUGV',
            'branch': 'CSE',
            'year': '1',
          },
        ),
      );
      expect(syllabus, isNotEmpty);

      final subjectsResp = await client.dio.get<Map<String, dynamic>>(
        '/api/subjects',
        queryParameters: {'university': 'JNTUGV'},
      );
      expect(subjectsResp.statusCode, 200);
      expect((subjectsResp.data?['subjects'] as List), isNotEmpty);

      // Unauthenticated private documents endpoint must return 401 safely.
      await expectLater(
        client.dio.get<Map<String, dynamic>>('/api/chitti/documents'),
        throwsA(
          isA<DioException>().having(
            (e) => e.response?.statusCode,
            'statusCode',
            401,
          ),
        ),
      );

      // 2. Chitti controller live streaming verification
      final container = ProviderContainer(
        overrides: [
          configProvider.overrideWithValue(testConfig),
          supabaseProvider.overrideWithValue(null),
          userProvider.overrideWithValue(null),
        ],
      );
      addTearDown(container.dispose);

      final controller = container.read(chatProvider.notifier);
      await controller.refresh();
      expect(container.read(chatProvider).online, true);

      // General mode real LLM streamed response
      await controller.send('Reply with exactly one word: Ready.');
      var state = container.read(chatProvider);
      expect(state.busy, false);
      expect(state.error, isNull);
      expect(state.messages.last.failed, false);
      expect(state.messages.last.text.trim(), isNotEmpty);

      // Digital Library mode real LLM streamed response
      controller.mode('library');
      await controller.send(
        'Briefly explain what JNTU R23 digital library covers.',
      );
      state = container.read(chatProvider);
      expect(state.busy, false);
      expect(state.error, isNull);
      expect(state.messages.last.failed, false);
      expect(state.messages.last.text.trim(), isNotEmpty);

      // Stream cancellation via CancelToken
      controller.mode('general');
      final longSend = controller.send(
        'Explain binary search trees, AVL trees, and B-trees in detail with examples.',
      );
      final deadline = DateTime.now().add(const Duration(seconds: 60));
      while (container.read(chatProvider).messages.last.text.isEmpty &&
          DateTime.now().isBefore(deadline)) {
        await Future<void>.delayed(const Duration(milliseconds: 50));
      }
      controller.stop();
      await longSend;
      state = container.read(chatProvider);
      expect(state.busy, false);
      expect(state.messages.last.stopped, true);

      // Post-cancellation follow-up request recovers cleanly
      await Future<void>.delayed(const Duration(seconds: 2));
      await controller.send('Reply with just the number: 4');
      state = container.read(chatProvider);
      expect(state.busy, false);
      expect(state.error, isNull);
      expect(state.messages.last.failed, false);
      expect(state.messages.last.text.trim(), isNotEmpty);
    },
    skip: _runLive ? false : 'Set --dart-define=RUN_LIVE=true to run live test',
    timeout: const Timeout(Duration(minutes: 4)),
  );
}
