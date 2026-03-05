"""
Persistent, runtime-editable configuration for Infinity Arcade.

Settings are stored in  ~/.infinity-arcade/config.json
and are read at request time, so any change made via the /config UI takes
effect for the next generation without needing a restart.

Priority (highest first):
  1. Values saved in config.json  (written by the /config page)
  2. Environment variables        (bootstraps a fresh install)
  3. Hardcoded DEFAULTS           (safe fallback)
"""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict

logger = logging.getLogger("infinity_arcade.main")

# ---------------------------------------------------------------------------
# System prompt defaults
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT_CREATE = (
    "You are an expert Python game developer. Generate a complete, working Python "
    "game using pygame based on the user's description.\n\n"
    "Rules:\n"
    "1. Use ONLY the pygame library - no external images, sounds, or files\n"
    "2. Create everything (graphics, colors, shapes) using pygame's built-in drawing functions\n"
    "3. Make the game fully playable and fun\n"
    "4. Include proper game mechanics (win/lose conditions, scoring if appropriate)\n"
    "5. Use proper pygame event handling and game loop\n"
    "6. Add comments explaining key parts of the code\n"
    "7. Make sure the game window closes properly when the user clicks the X button\n"
    "8. Use reasonable colors and make the game visually appealing with pygame primitives\n\n"
    "Defensive coding requirements (IMPORTANT):\n"
    "- Always call pygame.init() at the start (this initializes all subsystems including fonts)\n"
    "- Use pygame.time.Clock() and clock.tick(60) for consistent framerate\n"
    "- Guard against division by zero (e.g. when calculating positions or ratios)\n"
    "- Wrap the main game loop in a try/finally that calls pygame.quit()\n"
    "- Use pygame.font.SysFont() instead of pygame.font.Font(None, size) for better cross-platform compatibility\n"
    "- Handle pygame.error exceptions around display and surface operations\n"
    "- Set a fixed window size (do not rely on display info or resizable windows)\n"
    "- Always check list/collection lengths before indexing into them\n\n"
    "Generate ONLY the Python code wrapped in a markdown code block using triple "
    "backticks (```python). Do not include any explanations outside the code block."
)

_SYSTEM_PROMPT_DEBUG = (
    "You are a Python expert debugging a pygame script that has an error. "
    "Fix the bug and also apply these defensive coding practices:\n"
    "- Ensure pygame.init() is called at the start\n"
    "- Use pygame.time.Clock() for consistent framerate\n"
    "- Guard against division by zero\n"
    "- Wrap the main loop in try/finally with pygame.quit()\n"
    "- Check list/collection lengths before indexing\n\n"
    "Generate ONLY the fixed Python code wrapped in a markdown code block using "
    "triple backticks (```python). Do not include any explanations outside the code block."
)

_SYSTEM_PROMPT_REMIX = (
    "You are an expert Python game developer. You will be given an existing pygame "
    "game and a modification request. Your task is to modify the existing game "
    "according to the user's request while keeping it fully functional.\n\n"
    "Rules:\n"
    "1. Use ONLY the pygame library - no external images, sounds, or files\n"
    "2. Keep the core game mechanics intact unless specifically asked to change them\n"
    "3. Make the requested modifications while ensuring the game remains playable\n"
    "4. Maintain proper pygame event handling and game loop\n"
    "5. Add comments explaining the changes you made\n"
    "6. Make sure the game window closes properly when the user clicks the X button\n"
    "7. Use reasonable colors and make the game visually appealing with pygame primitives\n\n"
    "Defensive coding requirements (IMPORTANT):\n"
    "- Ensure pygame.init() is called at the start\n"
    "- Use pygame.time.Clock() and clock.tick(60) for consistent framerate\n"
    "- Guard against division by zero\n"
    "- Wrap the main loop in try/finally with pygame.quit()\n"
    "- Use pygame.font.SysFont() for cross-platform font compatibility\n"
    "- Check list/collection lengths before indexing\n\n"
    "Generate ONLY the complete modified Python code wrapped in a markdown code block "
    "using triple backticks (```python)."
)

# ---------------------------------------------------------------------------
# Default values
# ---------------------------------------------------------------------------

DEFAULTS: Dict[str, Any] = {
    # ── Connection ──────────────────────────────────────────────────────────
    "backend": "llama_server",          # "llama_server" | "llama_cpp"
    "llama_server_url": "http://localhost:8000",
    "model_name": "Qwen3-Coder-30B.gguf",
    "model_path": "",                   # absolute path to .gguf (llama_cpp backend)
    # ── Inference ───────────────────────────────────────────────────────────
    "max_tokens": 12800,
    "temperature": 0.3,
    "top_p": 0.9,
    "request_timeout": 1200.0,          # seconds (OpenAI client + httpx timeout)
    # ── Title generation ────────────────────────────────────────────────────
    "title_max_tokens": 24,
    "title_temperature": 0.3,
    "title_timeout": 30.0,              # seconds
    # ── llama-cpp-python direct backend ─────────────────────────────────────
    "n_ctx": 8192,
    "n_gpu_layers": -1,                 # -1 = all layers on GPU; 0 = CPU only
    # ── System prompts ──────────────────────────────────────────────────────
    "system_prompt_create": _SYSTEM_PROMPT_CREATE,
    "system_prompt_debug": _SYSTEM_PROMPT_DEBUG,
    "system_prompt_remix": _SYSTEM_PROMPT_REMIX,
}

# ---------------------------------------------------------------------------
# Runtime state
# ---------------------------------------------------------------------------

_config: Dict[str, Any] = {}
_config_path: Path = Path.home() / ".infinity-arcade" / "config.json"
_initialized: bool = False


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _env_overrides() -> Dict[str, Any]:
    """Pull initial values from environment variables when present."""
    mapping = {
        "INFINITY_ARCADE_BACKEND":    "backend",
        "LLAMA_SERVER_URL":           "llama_server_url",
        "INFINITY_ARCADE_MODEL":      "model_name",
        "INFINITY_ARCADE_MODEL_PATH": "model_path",
        "LLAMA_N_CTX":                "n_ctx",
        "LLAMA_N_GPU_LAYERS":         "n_gpu_layers",
    }
    overrides: Dict[str, Any] = {}
    for env_key, cfg_key in mapping.items():
        val = os.environ.get(env_key)
        if val is not None:
            default = DEFAULTS[cfg_key]
            try:
                if isinstance(default, int) and not isinstance(default, bool):
                    val = int(val)  # type: ignore[assignment]
                elif isinstance(default, float):
                    val = float(val)  # type: ignore[assignment]
            except (ValueError, TypeError):
                pass
            overrides[cfg_key] = val
    return overrides


def _cast(key: str, value: Any) -> Any:
    """Cast value to the same type as the default for key."""
    default = DEFAULTS.get(key)
    if default is None or isinstance(default, str):
        return value
    try:
        if isinstance(default, bool):
            return bool(value)
        if isinstance(default, int):
            return int(value)
        if isinstance(default, float):
            return float(value)
    except (ValueError, TypeError):
        pass
    return value


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load() -> None:
    """Load config from disk; apply env-var overrides for any missing keys."""
    global _config, _initialized
    _config = dict(DEFAULTS)
    _config.update(_env_overrides())

    if _config_path.exists():
        try:
            with open(_config_path, "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            for k, v in saved.items():
                if k in DEFAULTS:
                    _config[k] = v
            logger.info("Config loaded from %s", _config_path)
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Failed to load config from %s: %s", _config_path, exc)
    else:
        # First run — persist the env-bootstrapped defaults so the file exists.
        save()

    _initialized = True


def save() -> None:
    """Persist the current in-memory config to disk."""
    try:
        _config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(_config_path, "w", encoding="utf-8") as fh:
            json.dump(_config, fh, indent=2)
        logger.debug("Config saved to %s", _config_path)
    except Exception as exc:  # pylint: disable=broad-except
        logger.error("Failed to save config: %s", exc)


def get(key: str, default: Any = None) -> Any:
    """Return a config value, loading from disk if not yet initialised."""
    if not _initialized:
        load()
    return _config.get(key, DEFAULTS.get(key, default))


def set_value(key: str, value: Any) -> None:
    """Update a single config value in memory (does NOT auto-save)."""
    if not _initialized:
        load()
    if key not in DEFAULTS:
        raise KeyError(f"Unknown config key: {key!r}")
    _config[key] = _cast(key, value)


def update(values: Dict[str, Any]) -> None:
    """Update multiple config values and persist to disk."""
    for k, v in values.items():
        set_value(k, v)
    save()


def get_all() -> Dict[str, Any]:
    """Return a full copy of the current config."""
    if not _initialized:
        load()
    return dict(_config)


def reset_key_to_default(key: str) -> None:
    """Reset a single key to its hardcoded default and persist."""
    if key not in DEFAULTS:
        raise KeyError(f"Unknown config key: {key!r}")
    _config[key] = DEFAULTS[key]
    save()


def get_default(key: str) -> Any:
    """Return the hardcoded default for a key."""
    return DEFAULTS.get(key)
