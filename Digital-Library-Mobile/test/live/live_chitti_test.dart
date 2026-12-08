import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:digital_library/src/core/config/app_config.dart';
import 'package:digital_library/src/features/chitti/application/chat_controller.dart';
import 'package:digital_library/src/shared/providers/services.dart';

const _runLive = bool.fromEnvironment('RUN_LIVE');

// Live Flutter -> Next.js -> Chitti FastAPI -> Ollama verification.
// Run with: flutter test --dart-define=RUN_LIVE=true test/live/live_chitti_test.dart
void main() {
  setUpAll(() {
    if (_runLive) {
      HttpOverrides.global = null;
    }
  });

  test(
    'live Chitti health, general, library, and stream cancellation',
    () async {
      final apiBase =
          Platform.environment['LIVE_API_BASE_URL'] ?? 'http://127.0.0.1:3000';
      final container = ProviderContainer(
        overrides: [
          configProvider.overrideWithValue(AppConfig(apiUrl: apiBase)),
        ],
      );
      addTearDown(container.dispose);

      final controller = container.read(chatProvider.notifier);
      await controller.refresh();
      expect(container.read(chatProvider).online, true);

      // 1. General mode real LLM streamed response
      await controller.send('Reply with exactly one word: Ready.');
      var state = container.read(chatProvider);
      expect(state.busy, false);
      expect(state.error, isNull);
      expect(state.messages.last.failed, false);
      expect(state.messages.last.text.trim(), isNotEmpty);

      // 2. Digital Library mode real LLM streamed response
      controller.mode('library');
      await controller.send(
        'Briefly explain what JNTU R23 digital library covers.',
      );
      state = container.read(chatProvider);
      expect(state.busy, false);
      expect(state.error, isNull);
      expect(state.messages.last.failed, false);
      expect(state.messages.last.text.trim(), isNotEmpty);

      // 3. Stream cancellation via CancelToken releases upstream slot
      controller.mode('general');
      final longSend = controller.send(
        'Explain binary search trees, AVL trees, and B-trees in detail with examples.',
      );
      final deadline = DateTime.now().add(const Duration(seconds: 30));
      while (container.read(chatProvider).messages.last.text.isEmpty &&
          DateTime.now().isBefore(deadline)) {
        await Future<void>.delayed(const Duration(milliseconds: 50));
      }
      controller.stop();
      await longSend;
      state = container.read(chatProvider);
      expect(state.busy, false);
      expect(state.messages.last.stopped, true);

      // Give upstream disconnect 1s to finish releasing slot, then verify follow-up works.
      await Future<void>.delayed(const Duration(seconds: 1));
      await controller.send('Reply with just the number: 4');
      state = container.read(chatProvider);
      expect(state.busy, false);
      expect(state.error, isNull);
      expect(state.messages.last.failed, false);
      expect(state.messages.last.text.trim(), isNotEmpty);
    },
    skip: _runLive ? false : 'Set --dart-define=RUN_LIVE=true to run live test',
    timeout: const Timeout(Duration(minutes: 3)),
  );
}
