import 'package:flutter/material.dart';
import 'package:speech_to_text/speech_to_text.dart' as stt;

import '../../data/services/notalone_live_service.dart';
import '../swarm/notalone_cinematic_ui.dart';

class DynamicHumanSwarmScreen extends StatefulWidget {
  const DynamicHumanSwarmScreen({super.key});

  @override
  State<DynamicHumanSwarmScreen> createState() =>
      _DynamicHumanSwarmScreenState();
}

class _DynamicHumanSwarmScreenState extends State<DynamicHumanSwarmScreen> {
  final _service = NotAloneLiveService();
  final _situationController = TextEditingController();
  final _speech = stt.SpeechToText();
  final Set<String> _resources = {};
  final Set<String> _privacyBoundaries = {};

  Map<String, dynamic>? _result;
  bool _running = false;
  bool _speechAvailable = false;
  bool _listening = false;
  bool _voiceSubmitted = false;
  String? _error;
  String _voiceTranscript = '';
  String _capacity = 'limited';
  String _supportMode = 'one_step_at_a_time';

  static const _resourceOptions = [
    'Trusted person',
    'Safe device',
    'Internet access',
    'Some documents',
    'Temporary funds',
  ];
  static const _boundaryOptions = [
    'Do not contact anyone',
    'Do not share my location',
    'Do not involve family',
    'Do not contact my employer',
  ];

  @override
  void dispose() {
    _speech.stop();
    _situationController.dispose();
    super.dispose();
  }

  Future<void> _initSpeech() async {
    try {
      final available = await _speech.initialize(
        onStatus: (status) {
          if (!mounted) return;
          if (status == 'done' || status == 'notListening') {
            setState(() => _listening = false);
          }
        },
        onError: (error) {
          if (!mounted) return;
          setState(() {
            _listening = false;
            _error = 'Microphone: ${error.errorMsg}';
          });
        },
      );
      if (mounted) setState(() => _speechAvailable = available);
    } catch (_) {
      if (mounted) {
        setState(() {
          _speechAvailable = false;
          _error = 'Voice input is not available in this browser.';
        });
      }
    }
  }

  Future<void> _toggleVoice() async {
    if (_running) return;
    if (!_speechAvailable) {
      await _initSpeech();
      if (!_speechAvailable) {
        if (mounted) {
          setState(
            () => _error =
                'Microphone unavailable. You can still type the situation.',
          );
        }
        return;
      }
    }
    if (_listening) {
      await _speech.stop();
      if (!mounted) return;
      setState(() => _listening = false);
      if (_situationController.text.trim().isNotEmpty) await _run();
      return;
    }

    setState(() {
      _listening = true;
      _voiceSubmitted = false;
      _voiceTranscript = '';
      _error = null;
      _result = null;
    });
    try {
      await _speech.listen(
        listenOptions: stt.SpeechListenOptions(
          listenMode: stt.ListenMode.confirmation,
          partialResults: true,
          listenFor: const Duration(seconds: 45),
          pauseFor: const Duration(seconds: 3),
        ),
        onResult: (result) async {
          final words = result.recognizedWords.trim();
          if (words.isNotEmpty && mounted) {
            setState(() {
              _voiceTranscript = words;
              _situationController
                ..text = words
                ..selection = TextSelection.collapsed(offset: words.length);
            });
          }
          if (!result.finalResult || words.isEmpty || _voiceSubmitted) return;
          _voiceSubmitted = true;
          await _speech.stop();
          if (!mounted) return;
          setState(() => _listening = false);
          await _run();
        },
      );
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _listening = false;
        _error =
            'Voice input could not start. You can still type the situation.';
      });
    }
  }

  Future<void> _run() async {
    final situation = _situationController.text.trim();
    if (situation.isEmpty) {
      setState(() => _error = 'Describe the situation first.');
      return;
    }
    setState(() {
      _running = true;
      _error = null;
      _result = null;
    });
    try {
      final online = await _service.pingBackend();
      if (!online) {
        throw Exception('NotAlone backend is offline.');
      }
      final result = await _service.dynamicHumanSwarm(
        situation: situation,
        availableResources: _resources.toList(),
        humanContext: {
          'current_capacity': _capacity,
          'support_mode': _supportMode,
          'autonomy': 'guide_only',
          'privacy_boundaries': _privacyBoundaries.toList(),
          'trusted_support': _resources.contains('Trusted person')
              ? ['A trusted person chosen by me']
              : <String>[],
        },
      );
      if (!mounted) return;
      setState(() => _result = result);
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _running = false);
    }
  }

  Future<void> _adapt({
    required String response,
    String message = '',
    String? currentCapacity,
    bool blockCurrentStep = false,
  }) async {
    final previous = _result;
    if (previous == null) return;
    final nextStep = _map(previous['next_kindest_step']);
    setState(() {
      _running = true;
      _error = null;
    });
    try {
      final result = await _service.adaptHumanPlan(
        previousResult: previous,
        response: response,
        message: message,
        currentCapacity: currentCapacity,
        blockedActionIds: blockCurrentStep
            ? [nextStep['action_id']?.toString() ?? '']
            : const [],
      );
      if (!mounted) return;
      setState(() {
        _result = result;
        if (currentCapacity != null) _capacity = currentCapacity;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _running = false);
    }
  }

  void _loadDemo() {
    _situationController.text =
        'I am stranded abroad. I lost my documents and phone, need to '
        'return home within two days, and cannot access my bank account.';
    setState(() {
      _resources
        ..clear()
        ..addAll({'Internet access', 'Trusted person'});
      _privacyBoundaries
        ..clear()
        ..add('Do not contact anyone');
      _capacity = 'limited';
      _supportMode = 'one_step_at_a_time';
      _error = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Theme(
      data: ThemeData.dark(useMaterial3: true).copyWith(
        scaffoldBackgroundColor: const Color(0xFF070B14),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF8B5CF6),
          secondary: Color(0xFF22D3EE),
          surface: Color(0xFF111827),
        ),
      ),
      child: Scaffold(
        appBar: AppBar(
          backgroundColor: const Color(0xFF070B14),
          title: const Text('NotAlone'),
          actions: const [
            Padding(
              padding: EdgeInsets.only(right: 16),
              child: Center(
                child: _Badge(
                  label: 'OPENAI BUILD WEEK',
                  color: Color(0xFF22D3EE),
                ),
              ),
            ),
          ],
        ),
        body: SelectionArea(
          child: ListView(
            padding: const EdgeInsets.fromLTRB(20, 12, 20, 48),
            children: [
              const _Hero(),
              const SizedBox(height: 18),
              _VoiceCommandRing(
                available: _speechAvailable,
                listening: _listening,
                running: _running,
                transcript: _voiceTranscript,
                onTap: _toggleVoice,
              ),
              const SizedBox(height: 20),
              _inputPanel(),
              if (_running) ...[
                const SizedBox(height: 24),
                const _RunningPanel(),
              ],
              if (_error != null) ...[
                const SizedBox(height: 16),
                _ErrorPanel(message: _error!),
              ],
              if (_result != null) ...[
                const SizedBox(height: 28),
                _resultPanels(_result!),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _inputPanel() {
    return _Panel(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Prefer typing or adding details?',
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 6),
          const Text(
            'Everything below is optional when you use the voice ring. Add only '
            'what helps; never include passwords, PINs or recovery codes.',
            style: TextStyle(color: Colors.white60, height: 1.4),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _situationController,
            minLines: 4,
            maxLines: 8,
            enabled: !_running,
            decoration: InputDecoration(
              hintText: 'Describe the full human situation…',
              filled: true,
              fillColor: const Color(0xFF090E19),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(16),
                borderSide: const BorderSide(color: Colors.white12),
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Text(
            'How much capacity do you have right now?',
            style: TextStyle(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children:
                const [
                  ('very_low', 'Very little'),
                  ('limited', 'Limited'),
                  ('steady', 'I can focus'),
                ].map((option) {
                  return ChoiceChip(
                    label: Text(option.$2),
                    selected: _capacity == option.$1,
                    onSelected: _running
                        ? null
                        : (_) => setState(() => _capacity = option.$1),
                  );
                }).toList(),
          ),
          const SizedBox(height: 16),
          const Text(
            'How should NotAlone support you?',
            style: TextStyle(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children:
                const [
                  ('one_step_at_a_time', 'One step at a time'),
                  ('guided_plan', 'Guide me through it'),
                  ('full_overview', 'Show the full plan'),
                ].map((option) {
                  return ChoiceChip(
                    label: Text(option.$2),
                    selected: _supportMode == option.$1,
                    onSelected: _running
                        ? null
                        : (_) => setState(() => _supportMode = option.$1),
                  );
                }).toList(),
          ),
          const SizedBox(height: 16),
          const Text(
            'Your boundaries',
            style: TextStyle(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 4),
          const Text(
            'NotAlone must preserve these limits when it builds or revises the plan.',
            style: TextStyle(color: Colors.white60, height: 1.4),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: _boundaryOptions.map((boundary) {
              return FilterChip(
                label: Text(boundary),
                selected: _privacyBoundaries.contains(boundary),
                onSelected: _running
                    ? null
                    : (selected) => setState(() {
                        selected
                            ? _privacyBoundaries.add(boundary)
                            : _privacyBoundaries.remove(boundary);
                      }),
              );
            }).toList(),
          ),
          const SizedBox(height: 16),
          const Text(
            'Resources available now',
            style: TextStyle(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: _resourceOptions.map((resource) {
              return FilterChip(
                label: Text(resource),
                selected: _resources.contains(resource),
                onSelected: _running
                    ? null
                    : (selected) => setState(() {
                        selected
                            ? _resources.add(resource)
                            : _resources.remove(resource);
                      }),
              );
            }).toList(),
          ),
          const SizedBox(height: 20),
          Wrap(
            spacing: 12,
            runSpacing: 10,
            children: [
              FilledButton.icon(
                onPressed: _running ? null : _run,
                icon: const Icon(Icons.hub_outlined),
                label: const Text('Build around me'),
              ),
              OutlinedButton.icon(
                onPressed: _running ? null : _loadDemo,
                icon: const Icon(Icons.auto_awesome_outlined),
                label: const Text('Load demo situation'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _resultPanels(Map<String, dynamic> result) {
    final situation = _map(result['situation_model']);
    final plan = _map(result['swarm_plan']);
    final critic = _map(result['critic']);
    final trace = _map(result['trace']);
    final contract = _map(result['agency_contract']);
    final nextStep = _map(result['next_kindest_step']);
    final revision = _map(result['revision']);
    final agents = _listOfMaps(plan['agents']);
    final executionEvents = _listOfMaps(result['execution_events']);
    final actions = _listOfMaps(result['action_board']);
    final executionMode = trace['execution_mode']?.toString() ?? '';
    final provider = trace['provider']?.toString() ?? '';
    final isLive = !{
      'deterministic_fallback',
      'hybrid_fallback',
      '',
    }.contains(executionMode);
    final model = trace['architect_model']?.toString() ?? 'unknown model';
    final modeLabel = executionMode == 'hybrid_fallback'
        ? 'HYBRID FALLBACK'
        : isLive
        ? '${provider.toUpperCase()} MODEL LIVE'
        : 'SAFE FALLBACK';
    final runtimeDetail = executionMode == 'deterministic_fallback'
        ? 'Deterministic safety planner ? no model API'
        : executionMode == 'hybrid_fallback'
        ? '${provider.toUpperCase()} / $model ? partial model execution with fallback'
        : '${provider.toUpperCase()} / $model ? trace-confirmed model execution';

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            const Expanded(
              child: Text(
                'A plan that stays yours',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800),
              ),
            ),
            _Badge(
              label: modeLabel,
              color: isLive ? const Color(0xFF34D399) : Colors.orangeAccent,
            ),
          ],
        ),
        const SizedBox(height: 14),
        _NextKindestStepPanel(
          data: nextStep,
          revision: revision,
          running: _running,
          onContinue: () => _adapt(
            response: 'completed',
            message: 'I completed this step. Give me the next manageable step.',
          ),
          onTooMuch: () => _adapt(
            response: 'too_much',
            message: 'I need a smaller, lower-effort next step.',
            currentCapacity: 'very_low',
          ),
          onDifferentWay: () => _adapt(
            response: 'blocked',
            message: 'This step does not work for me. Offer a different route.',
            blockCurrentStep: true,
          ),
        ),
        const SizedBox(height: 14),
        _AgencyContractPanel(data: contract),
        const SizedBox(height: 14),
        _ActionBoard(items: actions),
        const SizedBox(height: 14),
        _Panel(
          child: ExpansionTile(
            tilePadding: EdgeInsets.zero,
            childrenPadding: const EdgeInsets.only(top: 10),
            title: const Text(
              'How the AI team worked',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            subtitle: const Text(
              'Situation model, generated team, execution proof and verification',
            ),
            children: [
              _SituationPanel(data: situation),
              const SizedBox(height: 14),
              _TeamPanel(plan: plan, agents: agents),
              const SizedBox(height: 14),
              _ExecutionPanel(events: executionEvents, trace: trace),
              const SizedBox(height: 14),
              _VerificationPanel(data: critic),
            ],
          ),
        ),
        const SizedBox(height: 14),
        _Panel(
          child: Row(
            children: [
              const Icon(Icons.lock_outline, color: Color(0xFF22D3EE)),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  '$runtimeDetail · '
                  'No hardware control · Human approval for critical steps',
                  style: const TextStyle(color: Colors.white70),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _VoiceCommandRing extends StatelessWidget {
  const _VoiceCommandRing({
    required this.available,
    required this.listening,
    required this.running,
    required this.transcript,
    required this.onTap,
  });

  final bool available;
  final bool listening;
  final bool running;
  final String transcript;
  final Future<void> Function() onTap;

  @override
  Widget build(BuildContext context) {
    final status = running
        ? 'Building your next safe step…'
        : listening
        ? 'Listening — speak naturally'
        : available
        ? 'Tap and speak'
        : 'Tap to enable the microphone';
    return Semantics(
      button: true,
      enabled: !running,
      label: listening
          ? 'NotAlone is listening. Tap to finish and start the plan.'
          : 'Speak to NotAlone. The plan starts when you finish speaking.',
      child: Column(
        children: [
          TweenAnimationBuilder<double>(
            tween: Tween(end: listening ? 1.06 : 1),
            duration: const Duration(milliseconds: 280),
            curve: Curves.easeOutCubic,
            builder: (context, scale, child) =>
                Transform.scale(scale: scale, child: child),
            child: Material(
              color: Colors.transparent,
              shape: const CircleBorder(),
              child: InkWell(
                key: const Key('build_week_voice_ring'),
                customBorder: const CircleBorder(),
                onTap: running ? null : () => onTap(),
                child: NotAloneRing(
                  size: 154,
                  stroke: 4,
                  hero: true,
                  glow: true,
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 240),
                    width: 104,
                    height: 104,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: listening
                          ? NotAlonePalette.cyan.withValues(alpha: 0.16)
                          : const Color(0xDD090E19),
                      boxShadow: listening
                          ? [
                              BoxShadow(
                                color: NotAlonePalette.cyan.withValues(
                                  alpha: 0.32,
                                ),
                                blurRadius: 28,
                              ),
                            ]
                          : null,
                    ),
                    child: Icon(
                      listening
                          ? Icons.graphic_eq_rounded
                          : Icons.mic_none_rounded,
                      size: listening ? 48 : 42,
                      color: listening ? NotAlonePalette.cyan : Colors.white,
                    ),
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: 10),
          Text(
            status,
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w800,
              color: listening ? NotAlonePalette.cyan : Colors.white,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            listening
                ? 'Tap again to finish now'
                : 'NotAlone starts automatically when you stop speaking.',
            textAlign: TextAlign.center,
            style: const TextStyle(color: Colors.white60, height: 1.35),
          ),
          if (transcript.isNotEmpty) ...[
            const SizedBox(height: 10),
            ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: Text(
                '“$transcript”',
                maxLines: 3,
                overflow: TextOverflow.ellipsis,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  color: Colors.white70,
                  fontStyle: FontStyle.italic,
                  height: 1.4,
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _Hero extends StatelessWidget {
  const _Hero();

  @override
  Widget build(BuildContext context) {
    return const Column(
      children: [
        Icon(Icons.blur_on, size: 72, color: Color(0xFFA78BFA)),
        SizedBox(height: 12),
        Text(
          'Your situation. Your boundaries.\nA plan built around you.',
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 34,
            height: 1.12,
            fontWeight: FontWeight.w900,
          ),
        ),
        SizedBox(height: 12),
        Text(
          'NotAlone adapts the AI team to your capacity, choices and trusted relationships.',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 16, color: Colors.white60),
        ),
      ],
    );
  }
}

class _NextKindestStepPanel extends StatelessWidget {
  const _NextKindestStepPanel({
    required this.data,
    required this.revision,
    required this.running,
    required this.onContinue,
    required this.onTooMuch,
    required this.onDifferentWay,
  });

  final Map<String, dynamic> data;
  final Map<String, dynamic> revision;
  final bool running;
  final VoidCallback onContinue;
  final VoidCallback onTooMuch;
  final VoidCallback onDifferentWay;

  @override
  Widget build(BuildContext context) {
    final effort = (data['estimated_effort'] ?? 'under_10_min')
        .toString()
        .replaceAll('_', ' ');
    return _Panel(
      title: 'YOUR NEXT KINDEST STEP',
      accent: const Color(0xFF34D399),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _Badge(
                label: 'REVISION ${revision['revision'] ?? 1}',
                color: const Color(0xFF22D3EE),
              ),
              _Badge(
                label: effort.toUpperCase(),
                color: const Color(0xFF34D399),
              ),
              const _Badge(label: 'YOU CAN PAUSE', color: Color(0xFFA78BFA)),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            data['title']?.toString() ?? '',
            style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 8),
          Text(
            data['instruction']?.toString() ?? '',
            style: const TextStyle(fontSize: 16, height: 1.5),
          ),
          if ((data['why_this_fits']?.toString() ?? '').isNotEmpty) ...[
            const SizedBox(height: 10),
            Text(
              'Why this step: ${data['why_this_fits']}',
              style: const TextStyle(color: Colors.white60, height: 1.4),
            ),
          ],
          const SizedBox(height: 18),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              FilledButton.icon(
                onPressed: running ? null : onContinue,
                icon: const Icon(Icons.check_circle_outline),
                label: const Text('I did this step'),
              ),
              OutlinedButton.icon(
                onPressed: running ? null : onTooMuch,
                icon: const Icon(Icons.self_improvement_outlined),
                label: const Text('This is too much'),
              ),
              TextButton.icon(
                onPressed: running ? null : onDifferentWay,
                icon: const Icon(Icons.alt_route_outlined),
                label: const Text('I need a different way'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _AgencyContractPanel extends StatelessWidget {
  const _AgencyContractPanel({required this.data});
  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    return _Panel(
      title: 'HUMAN AGENCY CONTRACT',
      accent: const Color(0xFFA78BFA),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            data['person_first_summary']?.toString() ?? '',
            style: const TextStyle(fontSize: 16, height: 1.45),
          ),
          const SizedBox(height: 10),
          const Text(
            'You remain in control. NotAlone can guide and adapt, never decide who '
            'to contact or what to share without your approval.',
            style: TextStyle(color: Colors.white70, height: 1.45),
          ),
          _BulletGroup(
            title: 'What matters now',
            items: _strings(data['what_matters_now']),
          ),
          _BulletGroup(
            title: 'Boundaries NotAlone must respect',
            items: _strings(data['respected_boundaries']),
            color: const Color(0xFFFBBF24),
          ),
          _BulletGroup(
            title: 'Our commitments to you',
            items: _strings(data['commitments']),
            color: const Color(0xFF34D399),
          ),
        ],
      ),
    );
  }
}

class _SituationPanel extends StatelessWidget {
  const _SituationPanel({required this.data});
  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    return _Panel(
      title: '1 · SITUATION MODEL',
      accent: const Color(0xFF22D3EE),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            data['summary']?.toString() ?? '',
            style: const TextStyle(fontSize: 16, height: 1.45),
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _Badge(
                label:
                    'URGENCY · ${(data['urgency'] ?? 'unknown').toString().toUpperCase()}',
                color: Colors.orangeAccent,
              ),
              ..._strings(data['domains']).map(
                (domain) => _Badge(
                  label: domain.replaceAll('_', ' ').toUpperCase(),
                  color: const Color(0xFF8B5CF6),
                ),
              ),
            ],
          ),
          _BulletGroup(title: 'Goals', items: _strings(data['goals'])),
          _BulletGroup(
            title: 'Missing information',
            items: _strings(data['missing_information']),
            color: Colors.orangeAccent,
          ),
        ],
      ),
    );
  }
}

class _TeamPanel extends StatelessWidget {
  const _TeamPanel({required this.plan, required this.agents});
  final Map<String, dynamic> plan;
  final List<Map<String, dynamic>> agents;

  @override
  Widget build(BuildContext context) {
    return _Panel(
      title: '2 · DYNAMIC TEAM',
      accent: const Color(0xFFA78BFA),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            plan['rationale']?.toString() ?? '',
            style: const TextStyle(color: Colors.white70, height: 1.4),
          ),
          const SizedBox(height: 12),
          ...agents.map((agent) {
            final subagents = _listOfMaps(agent['subagents']);
            return Container(
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFF090E19),
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: Colors.white10),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(
                        Icons.person_search_outlined,
                        color: Color(0xFFA78BFA),
                      ),
                      const SizedBox(width: 9),
                      Expanded(
                        child: Text(
                          agent['name']?.toString() ?? 'Specialist',
                          style: const TextStyle(fontWeight: FontWeight.w700),
                        ),
                      ),
                      if (subagents.isNotEmpty)
                        _Badge(
                          label: '${subagents.length} SUBAGENT',
                          color: const Color(0xFF22D3EE),
                        ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    agent['objective']?.toString() ?? '',
                    style: const TextStyle(color: Colors.white60, height: 1.4),
                  ),
                  ...subagents.map(
                    (subagent) => Padding(
                      padding: const EdgeInsets.only(top: 8, left: 12),
                      child: Text(
                        '↳ ${subagent['name']}: ${subagent['objective']}',
                        style: const TextStyle(
                          fontSize: 12,
                          color: Colors.white54,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            );
          }),
        ],
      ),
    );
  }
}

class _ExecutionPanel extends StatelessWidget {
  const _ExecutionPanel({required this.events, required this.trace});

  final List<Map<String, dynamic>> events;
  final Map<String, dynamic> trace;

  @override
  Widget build(BuildContext context) {
    return _Panel(
      title: '3 · INDEPENDENT EXECUTION TRACE',
      accent: const Color(0xFF60A5FA),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _Badge(
                label: '${trace['model_call_count'] ?? 0} MODEL CALLS',
                color: const Color(0xFF60A5FA),
              ),
              _Badge(
                label: '${trace['fallback_count'] ?? 0} FALLBACKS',
                color: (trace['fallback_count'] ?? 0) == 0
                    ? const Color(0xFF34D399)
                    : Colors.orangeAccent,
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (events.isEmpty)
            const Text(
              'No independent model calls were executed. Deterministic safety '
              'fallback is active.',
              style: TextStyle(color: Colors.white60),
            )
          else
            ...events.map((event) {
              final eventMode = event['mode']?.toString() ?? '';
              final isModelApi = eventMode != 'deterministic_fallback';
              final completed = event['status'] == 'completed';
              final color = isModelApi && completed
                  ? const Color(0xFF34D399)
                  : Colors.orangeAccent;
              return Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFF090E19),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: color.withValues(alpha: 0.3)),
                ),
                child: Row(
                  children: [
                    Icon(
                      event['kind'] == 'subagent'
                          ? Icons.account_tree_outlined
                          : Icons.smart_toy_outlined,
                      color: color,
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            event['agent_id']?.toString() ?? 'agent',
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                          Text(
                            'wave ${event['wave']} · ${event['kind']} · '
                            '${event['attempts']} attempt(s) · '
                            '${event['duration_ms']} ms',
                            style: const TextStyle(
                              fontSize: 11,
                              color: Colors.white54,
                            ),
                          ),
                        ],
                      ),
                    ),
                    _Badge(
                      label: isModelApi
                          ? eventMode.replaceAll('_', ' ').toUpperCase()
                          : 'FALLBACK',
                      color: color,
                    ),
                  ],
                ),
              );
            }),
        ],
      ),
    );
  }
}

class _ActionBoard extends StatelessWidget {
  const _ActionBoard({required this.items});
  final List<Map<String, dynamic>> items;

  static const _lane = {
    'do_now': ('DO NOW', Color(0xFF34D399), Icons.flash_on_outlined),
    'do_next': ('DO NEXT', Color(0xFF22D3EE), Icons.arrow_forward_outlined),
    'prepare': ('PREPARE', Color(0xFFA78BFA), Icons.inventory_2_outlined),
    'avoid': ('AVOID', Colors.orangeAccent, Icons.block_outlined),
    'escalate': ('ESCALATE', Color(0xFFF87171), Icons.support_agent_outlined),
  };

  @override
  Widget build(BuildContext context) {
    return _Panel(
      title: '4 · IMMEDIATE ACTION BOARD',
      accent: const Color(0xFF34D399),
      child: Column(
        children: items.map((item) {
          final config = _lane[item['lane']] ?? _lane['do_next']!;
          return Container(
            margin: const EdgeInsets.only(bottom: 10),
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: config.$2.withValues(alpha: 0.08),
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: config.$2.withValues(alpha: 0.35)),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(config.$3, color: config.$2),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        config.$1,
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w800,
                          color: config.$2,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        item['title']?.toString() ?? '',
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        item['instruction']?.toString() ?? '',
                        style: const TextStyle(
                          color: Colors.white70,
                          height: 1.4,
                        ),
                      ),
                      if ((item['estimated_effort']?.toString() ?? '')
                          .isNotEmpty) ...[
                        const SizedBox(height: 7),
                        Text(
                          'Effort · ${item['estimated_effort'].toString().replaceAll('_', ' ')}',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            color: config.$2,
                          ),
                        ),
                      ],
                      if ((item['why_it_fits_person']?.toString() ?? '')
                          .isNotEmpty)
                        Padding(
                          padding: const EdgeInsets.only(top: 5),
                          child: Text(
                            'Why it fits you · ${item['why_it_fits_person']}',
                            style: const TextStyle(
                              fontSize: 12,
                              color: Colors.white54,
                              height: 1.35,
                            ),
                          ),
                        ),
                      if ((item['alternative_if_blocked']?.toString() ?? '')
                          .isNotEmpty)
                        Padding(
                          padding: const EdgeInsets.only(top: 5),
                          child: Text(
                            'If this is hard · ${item['alternative_if_blocked']}',
                            style: const TextStyle(
                              fontSize: 12,
                              color: Color(0xFFA78BFA),
                              height: 1.35,
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
                if (item['requires_human_approval'] == true)
                  const Icon(
                    Icons.verified_user_outlined,
                    color: Colors.white54,
                  ),
              ],
            ),
          );
        }).toList(),
      ),
    );
  }
}

class _VerificationPanel extends StatelessWidget {
  const _VerificationPanel({required this.data});
  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final passed = data['passed'] == true;
    final claims = _listOfMaps(data['claim_ledger']);
    return _Panel(
      title: '5 · CRITIC & VERIFICATION',
      accent: passed ? const Color(0xFF34D399) : Colors.orangeAccent,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _Badge(
            label: passed ? 'VERIFIED' : 'REQUIRES VERIFICATION',
            color: passed ? const Color(0xFF34D399) : Colors.orangeAccent,
          ),
          _BulletGroup(
            title: 'Unresolved uncertainty',
            items: _strings(data['unresolved_uncertainty']),
            color: Colors.orangeAccent,
          ),
          _BulletGroup(
            title: 'Escalate to a human',
            items: _strings(data['professional_escalation']),
            color: const Color(0xFFF87171),
          ),
          _BulletGroup(
            title: 'Safety notes',
            items: _strings(data['safety_notes']),
          ),
          if (claims.isNotEmpty) ...[
            const SizedBox(height: 14),
            const Text(
              'Claim ledger',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 8),
            ...claims.map(
              (claim) => Padding(
                padding: const EdgeInsets.only(bottom: 7),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _Badge(
                      label:
                          '${claim['classification']} · ${claim['verification_status']}'
                              .toUpperCase(),
                      color: claim['verification_status'] == 'verified'
                          ? const Color(0xFF34D399)
                          : Colors.orangeAccent,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        claim['statement']?.toString() ?? '',
                        style: const TextStyle(
                          fontSize: 12,
                          color: Colors.white70,
                          height: 1.35,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _RunningPanel extends StatelessWidget {
  const _RunningPanel();

  @override
  Widget build(BuildContext context) {
    return const _Panel(
      child: Column(
        children: [
          LinearProgressIndicator(),
          SizedBox(height: 14),
          Text(
            'Building Situation Model → designing agents and subagents → '
            'running critic → preparing your action board…',
            textAlign: TextAlign.center,
            style: TextStyle(color: Colors.white70),
          ),
        ],
      ),
    );
  }
}

class _ErrorPanel extends StatelessWidget {
  const _ErrorPanel({required this.message});
  final String message;

  @override
  Widget build(BuildContext context) {
    return _Panel(
      child: Row(
        children: [
          const Icon(Icons.error_outline, color: Colors.orangeAccent),
          const SizedBox(width: 10),
          Expanded(child: Text(message)),
        ],
      ),
    );
  }
}

class _Panel extends StatelessWidget {
  const _Panel({required this.child, this.title, this.accent});
  final Widget child;
  final String? title;
  final Color? accent;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: const Color(0xE6111827),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: (accent ?? Colors.white).withValues(alpha: 0.2),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (title != null) ...[
            Text(
              title!,
              style: TextStyle(
                fontSize: 12,
                letterSpacing: 1.1,
                fontWeight: FontWeight.w800,
                color: accent ?? Colors.white70,
              ),
            ),
            const SizedBox(height: 14),
          ],
          child,
        ],
      ),
    );
  }
}

class _Badge extends StatelessWidget {
  const _Badge({required this.label, required this.color});
  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: color.withValues(alpha: 0.45)),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w800,
          color: color,
        ),
      ),
    );
  }
}

class _BulletGroup extends StatelessWidget {
  const _BulletGroup({
    required this.title,
    required this.items,
    this.color = Colors.white70,
  });
  final String title;
  final List<String> items;
  final Color color;

  @override
  Widget build(BuildContext context) {
    if (items.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          ...items.map(
            (item) => Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: Text(
                '• $item',
                style: TextStyle(color: color, height: 1.35),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

Map<String, dynamic> _map(Object? value) =>
    value is Map ? value.cast<String, dynamic>() : <String, dynamic>{};

List<Map<String, dynamic>> _listOfMaps(Object? value) => value is List
    ? value
          .whereType<Map>()
          .map((item) => item.cast<String, dynamic>())
          .toList()
    : <Map<String, dynamic>>[];

List<String> _strings(Object? value) =>
    value is List ? value.map((item) => item.toString()).toList() : const [];
