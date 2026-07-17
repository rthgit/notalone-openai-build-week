"""Application settings from environment variables (safe defaults)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_ENV_LOADED = False


def _load_env_files() -> None:
    """Load backend/.env then workspace root .env (does not override existing vars)."""
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    try:
        from dotenv import load_dotenv
    except ImportError:
        _ENV_LOADED = True
        return
    load_dotenv(_BACKEND_ROOT / ".env")
    load_dotenv(_BACKEND_ROOT.parent / ".env")
    _ENV_LOADED = True


VALID_PROVIDERS = frozenset({"mock", "heuristic", "regolo", "fireworks", "rocm_vlm", "cerebras"})


def _env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default).lower()).lower() in {"1", "true", "yes", "on"}


def _parse_chain(raw: str) -> list[str]:
    items = [part.strip().lower() for part in raw.split(",") if part.strip()]
    return [item for item in items if item in VALID_PROVIDERS]


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for Noesis Observer backend."""

    observer_mode: str = "mock"
    vision_backend: str = "mock"
    reasoning_backend: str = "local"
    provider_fallback_chain: tuple[str, ...] = ("regolo", "heuristic", "mock")

    frame_interval_seconds: int = 2
    max_frames: int = 12
    max_image_size: int = 1024
    vision_temperature: float = 0.1
    vision_max_tokens: int = 700

    upload_dir: Path = _BACKEND_ROOT / "uploads"
    frame_dir: Path = _BACKEND_ROOT / "extracted_frames"
    stage_delay_seconds: float = 0.35

    regolo_api_key: str = ""
    regolo_base_url: str = "https://api.regolo.ai/v1"
    regolo_vision_model: str = ""
    regolo_explanation_model: str = ""
    regolo_timeout_seconds: int = 60
    explanation_max_tokens: int = 280

    fireworks_api_key: str = ""
    fireworks_base_url: str = "https://api.fireworks.ai/inference/v1"
    fireworks_vision_model: str = ""
    fireworks_timeout_seconds: int = 60

    rocm_vlm_base_url: str = "http://localhost:8001/v1"
    rocm_vlm_api_key: str = ""
    rocm_vlm_model: str = ""
    rocm_vlm_timeout_seconds: int = 60

    cerebras_api_key: str = ""
    cerebras_base_url: str = "https://api.cerebras.ai/v1"
    cerebras_model: str = "gemma-4-31b"
    cerebras_timeout_seconds: int = 120
    structured_outputs_enabled: bool = True
    enable_cerebras_timing: bool = True

    amd_gpu_enabled: bool = False
    amd_gpu_verified: bool = False

    @property
    def frame_extraction_enabled(self) -> bool:
        return self.observer_mode == "frame_pipeline"

    @property
    def report_amd_gpu_enabled(self) -> bool:
        return self.amd_gpu_enabled and self.amd_gpu_verified

    @property
    def health_mode(self) -> str:
        if self.observer_mode == "mock":
            return "mock"
        if self.report_amd_gpu_enabled and self.vision_backend == "rocm_vlm":
            return "amd_gpu"
        if self.vision_backend in {"fireworks", "rocm_vlm", "regolo", "cerebras"}:
            return "frame_pipeline"
        if self.vision_backend == "heuristic":
            return "vlm_stub"
        return "frame_pipeline"

    @property
    def health_vision_backend(self) -> str:
        if self.vision_backend in VALID_PROVIDERS:
            return self.vision_backend
        return "disabled"

    @property
    def vision_model_name(self) -> str:
        mapping = {
            "regolo": self.regolo_vision_model,
            "fireworks": self.fireworks_vision_model,
            "rocm_vlm": self.rocm_vlm_model,
            "cerebras": self.cerebras_model,
        }
        model = mapping.get(self.vision_backend, "")
        return model or self.vision_backend

    def effective_provider_chain(self) -> list[str]:
        chain: list[str] = []
        for provider in (self.vision_backend, *self.provider_fallback_chain):
            if provider in VALID_PROVIDERS and provider not in chain:
                chain.append(provider)
        return chain

    def is_provider_configured(self, provider: str) -> bool:
        if provider in {"mock", "heuristic"}:
            return True
        if provider == "regolo":
            return bool(self.regolo_api_key.strip() and self.regolo_vision_model.strip())
        if provider == "fireworks":
            return bool(self.fireworks_api_key.strip() and self.fireworks_vision_model.strip())
        if provider == "rocm_vlm":
            return bool(self.rocm_vlm_base_url.strip() and self.rocm_vlm_model.strip())
        if provider == "cerebras":
            return bool(self.cerebras_api_key.strip() and self.cerebras_model.strip())
        return False

    @property
    def external_vision_configured(self) -> bool:
        if self.vision_backend in {"mock", "heuristic"}:
            return False
        return self.is_provider_configured(self.vision_backend)

    @property
    def explanation_configured(self) -> bool:
        return (
            self.reasoning_backend == "regolo"
            and bool(self.regolo_api_key.strip())
            and bool(self.regolo_explanation_model.strip())
        )

    @property
    def explanation_model_name(self) -> str:
        if self.explanation_configured:
            return self.regolo_explanation_model
        if self.reasoning_backend == "cerebras" and self.is_provider_configured("cerebras"):
            return self.cerebras_model
        return self.reasoning_backend

    def validate_provider_configured(self, provider: str) -> None:
        if provider == "regolo":
            if not self.regolo_api_key.strip():
                raise VisionSettingsError(
                    "REGOLO_API_KEY is required when using Regolo provider."
                )
            if not self.regolo_vision_model.strip():
                raise VisionSettingsError(
                    "REGOLO_VISION_MODEL is required when using Regolo provider."
                )
        elif provider == "fireworks":
            if not self.fireworks_api_key.strip():
                raise VisionSettingsError(
                    "FIREWORKS_API_KEY is required when using Fireworks provider."
                )
            if not self.fireworks_vision_model.strip():
                raise VisionSettingsError(
                    "FIREWORKS_VISION_MODEL is required when using Fireworks provider."
                )
        elif provider == "rocm_vlm":
            if not self.rocm_vlm_base_url.strip():
                raise VisionSettingsError(
                    "ROCM_VLM_BASE_URL is required when using ROCm/vLLM provider."
                )
            if not self.rocm_vlm_model.strip():
                raise VisionSettingsError(
                    "ROCM_VLM_MODEL is required when using ROCm/vLLM provider."
                )
        elif provider == "cerebras":
            if not self.cerebras_api_key.strip():
                raise VisionSettingsError(
                    "CEREBRAS_API_KEY is required when using Cerebras provider."
                )
            if not self.cerebras_model.strip():
                raise VisionSettingsError(
                    "CEREBRAS_MODEL is required when using Cerebras provider."
                )


class VisionSettingsError(Exception):
    """Missing or invalid external vision configuration."""


@lru_cache
def get_settings() -> Settings:
    _load_env_files()
    upload = Path(os.getenv("OBSERVER_UPLOAD_DIR", str(_BACKEND_ROOT / "uploads")))
    frames = Path(os.getenv("OBSERVER_FRAME_DIR", str(_BACKEND_ROOT / "extracted_frames")))
    return Settings(
        observer_mode=os.getenv("OBSERVER_MODE", "mock").strip().lower(),
        vision_backend=os.getenv("OBSERVER_VISION_BACKEND", "mock").strip().lower(),
        provider_fallback_chain=tuple(
            _parse_chain(
                os.getenv(
                    "OBSERVER_PROVIDER_FALLBACK_CHAIN",
                    "cerebras,regolo,heuristic,mock",
                )
            )
        ),
        frame_interval_seconds=int(os.getenv("OBSERVER_FRAME_INTERVAL_SECONDS", "2")),
        max_frames=int(os.getenv("OBSERVER_MAX_FRAMES", "12")),
        max_image_size=int(os.getenv("OBSERVER_MAX_IMAGE_SIZE", "1024")),
        vision_temperature=float(os.getenv("OBSERVER_VISION_TEMPERATURE", "0.1")),
        vision_max_tokens=int(os.getenv("OBSERVER_VISION_MAX_TOKENS", "700")),
        upload_dir=upload,
        frame_dir=frames,
        stage_delay_seconds=float(os.getenv("OBSERVER_STAGE_DELAY_SECONDS", "0.35")),
        regolo_api_key=os.getenv("REGOLO_API_KEY", ""),
        regolo_base_url=os.getenv("REGOLO_BASE_URL", "https://api.regolo.ai/v1").rstrip("/"),
        regolo_vision_model=os.getenv("REGOLO_VISION_MODEL", ""),
        regolo_explanation_model=os.getenv("REGOLO_EXPLANATION_MODEL", ""),
        regolo_timeout_seconds=int(os.getenv("REGOLO_TIMEOUT_SECONDS", "60")),
        explanation_max_tokens=int(os.getenv("OBSERVER_EXPLANATION_MAX_TOKENS", "280")),
        fireworks_api_key=os.getenv("FIREWORKS_API_KEY", ""),
        fireworks_base_url=os.getenv(
            "FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1"
        ).rstrip("/"),
        fireworks_vision_model=os.getenv("FIREWORKS_VISION_MODEL", ""),
        fireworks_timeout_seconds=int(os.getenv("FIREWORKS_TIMEOUT_SECONDS", "60")),
        rocm_vlm_base_url=os.getenv("ROCM_VLM_BASE_URL", "http://localhost:8001/v1").rstrip("/"),
        rocm_vlm_api_key=os.getenv("ROCM_VLM_API_KEY", ""),
        rocm_vlm_model=os.getenv("ROCM_VLM_MODEL", ""),
        rocm_vlm_timeout_seconds=int(os.getenv("ROCM_VLM_TIMEOUT_SECONDS", "60")),
        cerebras_api_key=os.getenv("CEREBRAS_API_KEY", ""),
        cerebras_base_url=os.getenv("CEREBRAS_BASE_URL", "https://api.cerebras.ai/v1").rstrip("/"),
        cerebras_model=os.getenv("CEREBRAS_MODEL", "gemma-4-31b"),
        cerebras_timeout_seconds=int(os.getenv("CEREBRAS_TIMEOUT_SECONDS", "120")),
        structured_outputs_enabled=_env_bool("OBSERVER_ENABLE_STRUCTURED_OUTPUTS", True),
        enable_cerebras_timing=_env_bool("OBSERVER_ENABLE_CEREBRAS_TIMING", True),
        reasoning_backend=os.getenv("OBSERVER_REASONING_BACKEND", "local").strip().lower(),
        amd_gpu_enabled=_env_bool("OBSERVER_AMD_GPU_ENABLED", False),
        amd_gpu_verified=_env_bool("OBSERVER_AMD_GPU_VERIFIED", False),
    )


def reset_settings_cache() -> None:
    get_settings.cache_clear()
    global _ENV_LOADED
    _ENV_LOADED = False
