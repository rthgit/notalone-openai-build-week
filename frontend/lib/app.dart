import 'package:flutter/material.dart';

import 'features/build_week/dynamic_human_swarm_screen.dart';
import 'features/swarm/notalone_cinematic_ui.dart';

class NotAloneApp extends StatelessWidget {
  const NotAloneApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'NotAlone',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: NotAlonePalette.deep,
        colorScheme: const ColorScheme.dark(
          primary: NotAlonePalette.violet,
          secondary: NotAlonePalette.cyan,
          surface: NotAlonePalette.deep,
        ),
        useMaterial3: true,
      ),
      home: const DynamicHumanSwarmScreen(),
    );
  }
}
