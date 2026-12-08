import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:digital_library/src/app/bootstrap.dart';

// Live, device-only journey. Run with the development config and existing server.
void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('real catalog: university to subject units', (tester) async {
    await bootstrap();
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('R23'), 180);
    await tester.tap(find.text('R23'));
    await tester.scrollUntilVisible(find.text('JNTUGV'), 180);
    await tester.tap(find.text('JNTUGV'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('CSE'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('1st Year'));
    await tester.pumpAndSettle(const Duration(milliseconds: 100));
    await tester.scrollUntilVisible(find.text('Semester 1'), 150);
    await tester.tap(find.text('Semester 1'));
    await tester.pumpAndSettle(const Duration(milliseconds: 100));
    expect(find.text('Subject List'), findsOneWidget);
    final firstSubject = find.textContaining('Linear Algebra and Calculus');
    await tester.scrollUntilVisible(firstSubject, 150);
    await tester.tap(firstSubject.first);
    await tester.pumpAndSettle(const Duration(milliseconds: 100));
    expect(find.text('Linear Algebra and Calculus - Units'), findsOneWidget);
    expect(find.text('View All Subjects'), findsOneWidget);
    expect(tester.takeException(), isNull);
    await tester.tap(find.text('View All Subjects'));
    await tester.pumpAndSettle(const Duration(milliseconds: 100));
    await tester.enterText(find.byType(TextField), 'zzzz-no-matching-subject');
    await tester.pumpAndSettle();
    expect(
      find.text('No subjects found matching your search.'),
      findsOneWidget,
    );
  });
}
