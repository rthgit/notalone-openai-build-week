/// Runtime configuration for NotAlone.
class AppConfig {
  static const appName = 'NotAlone';
  static const tagline =
      'Your situation. Your boundaries. A plan built around you.';
  static const swarmTagline =
      "You're not alone. The right agents appear when reality gets complex.";

  /// Backend API base URL (Phase 2).
  static const backendBaseUrl = String.fromEnvironment(
    'OBSERVER_API_URL',
    defaultValue: 'http://127.0.0.1:8001',
  );

  /// Live mode — requires NotAlone backend on [backendBaseUrl].
  static const useMockMode = bool.fromEnvironment(
    'OBSERVER_MOCK_MODE',
    defaultValue: false,
  );

  static const showRuntimeModeBanner = true;

  static String get runtimeModeLabel =>
      useMockMode ? 'Legacy demo (deprecated)' : 'Live · backend required';

  static String get amdGpuLabel => 'AMD-ready architecture';

  @Deprecated('Use backendBaseUrl')
  static const apiBaseUrl = backendBaseUrl;
}
