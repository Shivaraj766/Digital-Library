import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:digital_library/src/app/app.dart';
import 'package:digital_library/src/core/config/app_config.dart';
import 'package:digital_library/src/features/auth/presentation/auth_screen.dart';
import 'package:digital_library/src/features/chitti/application/chat_controller.dart';
import 'package:digital_library/src/features/chitti/data/chitti_repository.dart';
import 'package:digital_library/src/features/chitti/presentation/chitti_screen.dart';
import 'package:digital_library/src/features/subjects/presentation/catalog_screen.dart';
import 'package:digital_library/src/design_system/theme/library_theme.dart';
import 'package:digital_library/src/shared/providers/services.dart';

class _OfflineChitti extends ChittiRepository {
  _OfflineChitti() : super(Dio());
  @override
  Future<Map<String, dynamic>> health() async => {
    'backendReady': false,
    'backendHealthy': false,
  };
}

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

  testWidgets('branches baseline 390', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      ProviderScope(
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: libraryTheme(),
          home: const CatalogScreen(
            stage: 'branches',
            query: {'regulation': 'R23', 'university': 'JNTUGV'},
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('baselines/branches-390.png'),
    );
  });

  testWidgets('login baseline 390', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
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
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: libraryTheme(),
          home: const AuthScreen(mode: 'login'),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('baselines/login-390.png'),
    );
  });

  testWidgets('chitti baseline 390', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          configProvider.overrideWithValue(
            const AppConfig(apiUrl: 'https://example.test'),
          ),
          nowProvider.overrideWithValue(() => DateTime(2026, 12, 7, 12, 45)),
          chittiRepositoryProvider.overrideWithValue(_OfflineChitti()),
        ],
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: libraryTheme(),
          home: const ChittiScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile('baselines/chitti-390.png'),
    );
  });

  testWidgets('home app 390 smoke', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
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
    expect(find.text('Digital Library'), findsWidgets);
  });
}
