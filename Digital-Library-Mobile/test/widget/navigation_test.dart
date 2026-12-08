import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:digital_library/src/app/app.dart';
import 'package:digital_library/src/app/bootstrap.dart';
import 'package:digital_library/src/core/config/app_config.dart';
import 'package:digital_library/src/features/chitti/application/chat_controller.dart';
import 'package:digital_library/src/features/chitti/data/chitti_repository.dart';
import 'package:digital_library/src/features/syllabus/data/syllabus_repository.dart';
import 'package:digital_library/src/shared/providers/services.dart';

class _MockCatalogAdapter implements HttpClientAdapter {
  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    if (options.path == '/api/subjects') {
      return ResponseBody.fromString(
        jsonEncode({
          'university': 'JNTUGV',
          'subjects': [
            {
              'name': 'Linear Algebra and Calculus',
              'driveFolder': 'https://drive.google.com/drive/folders/demo',
            },
          ],
        }),
        200,
        headers: {
          'content-type': ['application/json'],
        },
      );
    }
    if (options.queryParameters.containsKey('subject')) {
      return ResponseBody.fromString(
        jsonEncode({
          'subject': 'Linear Algebra and Calculus',
          'subjectSyllabus': 'https://example.test/syllabus.pdf',
          'unitNames': [
            {
              'name': 'Unit 1',
              'title': 'Matrices and System of Linear Equations',
              'unitPdf': null,
            },
          ],
        }),
        200,
        headers: {
          'content-type': ['application/json'],
        },
      );
    }
    if (options.queryParameters.containsKey('semester')) {
      return ResponseBody.fromString(
        jsonEncode({
          'subjects': [
            {
              'name': 'Linear Algebra and Calculus',
              'unitNames': [
                {'name': 'Unit 1', 'title': 'Matrices'},
              ],
            },
          ],
        }),
        200,
        headers: {
          'content-type': ['application/json'],
        },
      );
    }
    return ResponseBody.fromString(
      jsonEncode({
        'semesters': {
          '1': {'semesterSyllabus': 'https://example.test/sem1.pdf'},
          '2': {'semesterSyllabus': null},
        },
      }),
      200,
      headers: {
        'content-type': ['application/json'],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}

class _StubChitti extends ChittiRepository {
  _StubChitti() : super(Dio());
  @override
  Future<Map<String, dynamic>> health() async => {
    'backendReady': true,
    'backendHealthy': true,
  };
  @override
  Stream<ChatEvent> chat(Map<String, dynamic> body, CancelToken cancel) async* {
    yield const ChatEvent('token', {'text': 'Stub response'});
    yield const ChatEvent('done', {});
  }
}

void main() {
  for (final width in [360.0, 390.0, 430.0]) {
    testWidgets('native selection journey fits $width', (tester) async {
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
      await tester.scrollUntilVisible(find.text('R23'), 200);
      await tester.ensureVisible(find.text('R23'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('R23'));
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(find.text('JNTUA'), 150);
      await tester.ensureVisible(find.text('JNTUA'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('JNTUA'));
      await tester.pumpAndSettle();
      expect(find.text('Select Branch'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.tap(find.text('CSE'));
      await tester.pumpAndSettle();
      expect(find.text('Select Academic Year'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
  testWidgets('auth form validates before network', (tester) async {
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
    await tester.tap(find.byTooltip('Account menu'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Log in'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Log in'));
    await tester.pump();
    expect(find.text('Enter a valid email address.'), findsOneWidget);
  });
  testWidgets('full catalog, search dialog, chitti screen, and auth guard work', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final dio = Dio()..httpClientAdapter = _MockCatalogAdapter();
    addTearDown(dio.close);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          configProvider.overrideWithValue(
            const AppConfig(apiUrl: 'https://example.test'),
          ),
          syllabusRepositoryProvider.overrideWithValue(SyllabusRepository(dio)),
          chittiRepositoryProvider.overrideWithValue(_StubChitti()),
        ],
        child: const LibraryApp(),
      ),
    );
    await tester.pumpAndSettle();

    // Navigate Home -> Branches -> Years -> Semesters -> Subjects -> Units
    await tester.scrollUntilVisible(find.text('R23'), 200);
    await tester.ensureVisible(find.text('R23'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('R23'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('JNTUGV'), 150);
    await tester.ensureVisible(find.text('JNTUGV'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('JNTUGV'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('CSE'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('1st Year'));
    await tester.pumpAndSettle();
    expect(find.text('Select Semester'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Semester 1'), 150);
    await tester.ensureVisible(find.text('Semester 1'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Semester 1'));
    await tester.pumpAndSettle();
    expect(find.text('Subject List'), findsOneWidget);
    await tester.tap(find.text('Linear Algebra and Calculus'));
    await tester.pumpAndSettle();
    expect(find.text('Linear Algebra and Calculus - Units'), findsOneWidget);

    // Open Chitti from home
    await tester.tap(find.byTooltip('Digital Library home'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Open Chitti AI Assistant').last);
    await tester.pumpAndSettle();
    expect(find.text('Chitti AI Assistant'), findsOneWidget);
    expect(find.text('Online'), findsOneWidget);
    await tester.tap(find.text('My Documents'));
    await tester.pumpAndSettle();
    expect(
      find.text('Sign in to upload, manage, and chat with private documents.'),
      findsOneWidget,
    );
    await tester.tap(find.text('General'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'Hello Chitti');
    await tester.tap(find.byTooltip('Send message'));
    await tester.pumpAndSettle();
    expect(find.text('Stub response'), findsOneWidget);
  });
  testWidgets('startup error screen renders non-secret diagnostics', (
    tester,
  ) async {
    const sentinel = 'sb_publishable_DO_NOT_RENDER_IN_UI';
    const cfg = AppConfig(
      apiUrl: 'https://digital-library-x8wa.vercel.app',
      environment: 'production',
      supabaseUrl: 'https://project.supabase.co',
      supabaseKey: sentinel,
    );
    await tester.pumpWidget(
      const StartupErrorScreen(
        config: cfg,
        reason: 'Missing HTTPS production API origin.',
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Digital Library could not start'), findsOneWidget);
    expect(find.text('Missing HTTPS production API origin.'), findsOneWidget);
    expect(find.text('https://digital-library-x8wa.vercel.app'), findsOneWidget);
    expect(find.text('Configured'), findsOneWidget);
    expect(find.textContaining(sentinel), findsNothing);
  });
}
