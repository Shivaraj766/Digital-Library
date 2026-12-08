import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:digital_library/src/app/app.dart';
import 'package:digital_library/src/core/config/app_config.dart';
import 'package:digital_library/src/shared/providers/services.dart';

void main() {
  setUpAll(() async {
    for (final font in [
      ('Roboto', 'Roboto-Regular.ttf'),
      ('MaterialIcons', 'MaterialIcons-Regular.otf'),
    ]) {
      final loader = FontLoader(font.$1)
        ..addFont(
          File('test/fonts/${font.$2}')
              .readAsBytes()
              .then((bytes) => ByteData.sublistView(bytes)),
        );
      await loader.load();
    }
  });
  for (final width in [360.0, 390.0, 430.0]) {
    testWidgets('home baseline $width', (tester) async {
      tester.view.physicalSize = Size(width, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            configProvider.overrideWithValue(
              const AppConfig(apiUrl: 'https://example.test'),
            ),
          ],
          child: const LibraryApp(),
        ),
      );
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(MaterialApp),
        matchesGoldenFile('baselines/home-${width.toInt()}.png'),
      );
    });
  }
}
