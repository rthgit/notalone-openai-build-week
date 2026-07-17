import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:noesis_observer/app.dart';

void main() {
  testWidgets('App renders person-centered Build Week experience', (
    tester,
  ) async {
    await tester.pumpWidget(NotAloneApp());
    await tester.pumpAndSettle();

    expect(find.text('NotAlone'), findsWidgets);
    expect(
      find.text('Your situation. Your boundaries.\nA plan built around you.'),
      findsOneWidget,
    );
    expect(find.byKey(const Key('build_week_voice_ring')), findsOneWidget);
    expect(
      find.text('NotAlone starts automatically when you stop speaking.'),
      findsOneWidget,
    );
    await tester.drag(find.byType(ListView), const Offset(0, -650));
    await tester.pumpAndSettle();
    expect(find.text('Prefer typing or adding details?'), findsOneWidget);
    expect(find.text('Build around me'), findsOneWidget);
    expect(find.text('Trusted person'), findsOneWidget);
    expect(
      find.text('How much capacity do you have right now?'),
      findsOneWidget,
    );
    expect(find.text('One step at a time'), findsOneWidget);
    expect(find.text('Your boundaries'), findsOneWidget);
    expect(find.text('Do not contact anyone'), findsOneWidget);
    expect(find.text('Drone'), findsNothing);
    expect(find.text('Robot'), findsNothing);
    expect(find.text('Vehicle'), findsNothing);
  });
}
