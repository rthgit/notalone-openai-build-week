import 'dart:convert';

import 'package:http/http.dart' as http;

import '../../config/app_config.dart';

/// Live NotAlone API — auto-detects backend port (8001 / 8000).
class NotAloneLiveService {
  NotAloneLiveService({http.Client? client})
    : _client = client ?? http.Client();

  final http.Client _client;
  String _apiBase = AppConfig.backendBaseUrl;

  String get apiBase => _apiBase;

  static const _fallbackBases = [
    'http://127.0.0.1:8001',
    'http://localhost:8001',
    'http://127.0.0.1:8000',
    'http://localhost:8000',
  ];

  Uri _uri(String path) => Uri.parse('$_apiBase$path');

  Future<Map<String, dynamic>> intake({
    required String userSignal,
    String frameObservation = '',
    String deviceType = 'phone',
    List<String> detectedObjects = const [],
    double riskScore = 0,
    double uncertaintyScore = 0,
    bool hardwareConnected = true,
    Map<String, dynamic> sensorSignals = const {},
    String? emergencyTrigger,
    bool privacyMode = false,
  }) async {
    final resp = await _client
        .post(
          _uri('/notalone/intake'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'user_signal': userSignal,
            'frame_observation': frameObservation,
            'device_type': deviceType,
            'detected_objects': detectedObjects,
            'risk_score': riskScore,
            'uncertainty_score': uncertaintyScore,
            'hardware_connected': hardwareConnected,
            'sensor_signals': sensorSignals,
            'emergency_trigger': emergencyTrigger,
            'privacy_mode': privacyMode,
            'simulation_mode': true,
          }),
        )
        .timeout(const Duration(seconds: 20));
    if (resp.statusCode == 400) {
      final err = jsonDecode(resp.body) as Map<String, dynamic>;
      throw IntakeValidationException(
        err['detail']?.toString() ?? 'Input required',
      );
    }
    if (resp.statusCode != 200) {
      throw Exception('Backend HTTP ${resp.statusCode} @ $_apiBase');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> dynamicHumanSwarm({
    required String situation,
    List<String> availableResources = const [],
    String locale = 'en',
    Map<String, dynamic> humanContext = const {},
  }) async {
    final resp = await _client
        .post(
          _uri('/build-week/dynamic-swarm'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'situation': situation,
            'available_resources': availableResources,
            'locale': locale,
            'human_context': humanContext,
          }),
        )
        .timeout(const Duration(seconds: 120));
    if (resp.statusCode == 422 || resp.statusCode == 400) {
      final err = jsonDecode(resp.body) as Map<String, dynamic>;
      throw IntakeValidationException(
        err['detail']?.toString() ?? 'Describe the situation first',
      );
    }
    if (resp.statusCode != 200) {
      throw Exception('Build Week API HTTP ${resp.statusCode} @ $_apiBase');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> adaptHumanPlan({
    required Map<String, dynamic> previousResult,
    required String response,
    String message = '',
    List<String> blockedActionIds = const [],
    List<String> newBoundaries = const [],
    String? currentCapacity,
    String locale = 'en',
  }) async {
    final feedback = <String, dynamic>{
      'response': response,
      'message': message,
      'blocked_action_ids': blockedActionIds,
      'new_boundaries': newBoundaries,
    };
    if (currentCapacity != null) {
      feedback['current_capacity'] = currentCapacity;
    }
    final resp = await _client
        .post(
          _uri('/build-week/adapt'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'previous_result': previousResult,
            'feedback': feedback,
            'locale': locale,
          }),
        )
        .timeout(const Duration(seconds: 120));
    if (resp.statusCode == 422 || resp.statusCode == 400) {
      final err = jsonDecode(resp.body) as Map<String, dynamic>;
      throw IntakeValidationException(
        err['detail']?.toString() ?? 'The plan could not be adapted',
      );
    }
    if (resp.statusCode != 200) {
      throw Exception('Plan adaptation HTTP ${resp.statusCode} @ $_apiBase');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> missionEvent({
    required String missionId,
    required String eventType,
    Map<String, dynamic> payload = const {},
  }) async {
    final resp = await _client
        .post(
          _uri('/missions/$missionId/event'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'event_type': eventType, 'payload': payload}),
        )
        .timeout(const Duration(seconds: 10));
    if (resp.statusCode != 200) {
      throw Exception('Mission event HTTP ${resp.statusCode}');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> fetchMission(String missionId) async {
    final resp = await _client
        .get(_uri('/missions/$missionId'))
        .timeout(const Duration(seconds: 10));
    if (resp.statusCode != 200) {
      throw Exception('Mission fetch HTTP ${resp.statusCode}');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<void> closeMission(
    String missionId, {
    String state = 'resolved',
  }) async {
    final resp = await _client
        .post(
          _uri('/missions/$missionId/close'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'state': state}),
        )
        .timeout(const Duration(seconds: 10));
    if (resp.statusCode != 200) {
      throw Exception('Mission close HTTP ${resp.statusCode}');
    }
  }

  Future<Map<String, dynamic>> humanFlowNextStep({
    required Map<String, dynamic> situationAutopilot,
    Map<String, dynamic> safetyGate = const {},
    Map<String, dynamic>? proofSummary,
    String deviceType = 'phone',
    String userMode = 'human',
    double riskScore = 0,
    double uncertaintyScore = 0,
  }) async {
    final resp = await _client
        .post(
          _uri('/human-flow/next-step'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'situation_autopilot': situationAutopilot,
            'safety_gate': safetyGate,
            'proof_summary': proofSummary,
            'device_type': deviceType,
            'user_mode': userMode,
            'risk_score': riskScore,
            'uncertainty_score': uncertaintyScore,
          }),
        )
        .timeout(const Duration(seconds: 12));
    if (resp.statusCode != 200) {
      throw Exception('Human flow HTTP ${resp.statusCode}');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> emergencyStart({
    required String trigger,
    required String deviceType,
    String sceneSummary = '',
    String? missionId,
    bool silentMode = false,
    double riskScore = 0,
  }) async {
    final body = <String, dynamic>{
      'trigger': trigger,
      'device_type': deviceType,
      'device_id': '${deviceType}_live',
      'scene_summary': sceneSummary,
      'risk_score': riskScore,
      'silent_mode_enabled': silentMode,
      'simulation_mode': true,
    };
    if (missionId != null) {
      body['mission_id'] = missionId;
    }
    final resp = await _client
        .post(
          _uri('/emergency/start'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode(body),
        )
        .timeout(const Duration(seconds: 15));
    if (resp.statusCode != 200) {
      throw Exception('Emergency start HTTP ${resp.statusCode}');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> emergencyConfirm({
    required String sessionId,
    String action = 'confirm_guardian_notify',
    bool notifyGuardians = false,
  }) async {
    final resp = await _client
        .post(
          _uri('/emergency/confirm'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'session_id': sessionId,
            'action': action,
            'notify_guardians': notifyGuardians,
          }),
        )
        .timeout(const Duration(seconds: 10));
    if (resp.statusCode != 200) {
      throw Exception('Emergency confirm HTTP ${resp.statusCode}');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> emergencyCancel(String sessionId) async {
    final resp = await _client
        .post(
          _uri('/emergency/cancel'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'session_id': sessionId}),
        )
        .timeout(const Duration(seconds: 10));
    if (resp.statusCode != 200) {
      throw Exception('Emergency cancel HTTP ${resp.statusCode}');
    }
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>?> fetchMissionProof(String missionId) async {
    final resp = await _client
        .get(_uri('/missions/$missionId/proof'))
        .timeout(const Duration(seconds: 8));
    if (resp.statusCode != 200) return null;
    final data = jsonDecode(resp.body) as Map<String, dynamic>;
    return (data['proof'] as Map?)?.cast<String, dynamic>();
  }

  Future<bool> pingBackend() async {
    final candidates = <String>{AppConfig.backendBaseUrl, ..._fallbackBases};
    for (final base in candidates) {
      try {
        final uri = Uri.parse('$base/notalone/health');
        final resp = await _client.get(uri).timeout(const Duration(seconds: 3));
        if (resp.statusCode == 200) {
          _apiBase = base;
          return true;
        }
      } catch (_) {}
    }
    return false;
  }
}

class IntakeValidationException implements Exception {
  IntakeValidationException(this.message);
  final String message;
  @override
  String toString() => message;
}

/// Input channel — how the user connects, NOT a pre-baked scenario.
class NotAloneInputChannel {
  const NotAloneInputChannel({
    required this.id,
    required this.label,
    required this.deviceType,
    required this.iconName,
    required this.situationHint,
    required this.frameHint,
    required this.routeDescription,
    this.prefersCamera = false,
    this.prefersWearable = false,
  });

  final String id;
  final String label;
  final String deviceType;
  final String iconName;
  final String situationHint;
  final String frameHint;
  final String routeDescription;
  final bool prefersCamera;
  final bool prefersWearable;

  static const all = [
    NotAloneInputChannel(
      id: 'phone',
      label: 'Phone',
      deviceType: 'phone',
      iconName: 'phone',
      situationHint: 'Descrivi cosa sta succedendo…',
      frameHint: 'Camera telefono (opzionale): cosa vedi ora',
      routeDescription:
          'Voce, testo e camera del telefono per safety personale.',
    ),
    NotAloneInputChannel(
      id: 'glasses',
      label: 'Smart glasses',
      deviceType: 'smart_glasses',
      iconName: 'glasses',
      situationHint: 'Cosa vedi davanti a te con gli occhiali?',
      frameHint: 'Frame occhiali: oggetti, persone o rischi visibili',
      routeDescription: 'Overlay hands-free: istruzioni brevi mentre cammini.',
      prefersCamera: true,
    ),
    NotAloneInputChannel(
      id: 'drone',
      label: 'Drone',
      deviceType: 'drone_camera',
      iconName: 'drone',
      situationHint: 'Cosa deve ispezionare il drone?',
      frameHint: 'Vista drone: area, ostacoli, persone o danni visibili',
      routeDescription: 'Ispezione aerea con safety gate e human approval.',
      prefersCamera: true,
    ),
    NotAloneInputChannel(
      id: 'robot',
      label: 'Robot',
      deviceType: 'robot_camera',
      iconName: 'robot',
      situationHint: 'Cosa deve controllare il robot sul campo?',
      frameHint: 'Camera robot: componenti, guasti o zone non sicure',
      routeDescription: 'Robot on-site: visione + coordinamento multi-agent.',
      prefersCamera: true,
    ),
    NotAloneInputChannel(
      id: 'car',
      label: 'Vehicle',
      deviceType: 'car_camera',
      iconName: 'car',
      situationHint: 'Cosa sta succedendo intorno al veicolo?',
      frameHint: 'Dashcam / telecamera veicolo: strada, ostacoli, incidente',
      routeDescription: 'Sicurezza stradale e assistenza da camera veicolo.',
      prefersCamera: true,
    ),
    NotAloneInputChannel(
      id: 'watch',
      label: 'Wearable',
      deviceType: 'smartwatch',
      iconName: 'watch',
      situationHint: 'Segnala come ti senti o cosa è successo al polso.',
      frameHint: 'Contesto wearable: attività, caduta, battito o panico',
      routeDescription: 'Vitali, caduta e SOS silenzioso dal wearable.',
      prefersWearable: true,
    ),
  ];

  static NotAloneInputChannel byId(String id) =>
      all.firstWhere((c) => c.id == id, orElse: () => all.first);
}
