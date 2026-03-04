"""
Local LLM backend that replaces the Lemonade Server dependency.

Supports two backends (selected via INFINITY_ARCADE_BACKEND env var):

  llama_server  (default)
    Talks to a running llama.cpp server (or any OpenAI-compatible server)
    at the URL given by LLAMA_SERVER_URL (default: http://localhost:8000).

  llama_cpp
    Loads a GGUF model file directly via llama-cpp-python.
    Set INFINITY_ARCADE_MODEL_PATH to the absolute path of the .gguf file.
"""

import logging
import os
import sys
from typing import Optional, Tuple

import httpx

logger = logging.getLogger("infinity_arcade.main")

# ---------------------------------------------------------------------------
# Environment-driven configuration
# ---------------------------------------------------------------------------

LLAMA_SERVER_URL: str = os.environ.get("LLAMA_SERVER_URL", "http://localhost:8000")
DEFAULT_MODEL_NAME: str = os.environ.get(
    "INFINITY_ARCADE_MODEL", "Qwen3-Coder-30B.gguf"
)


class LocalLLMBackend:
    """
    Drop-in replacement for LemonadeClient.

    All methods that the rest of the app previously called on lemonade_handle
    are implemented here.  Lemonade-specific concepts (installation, server
    management, model download) are stubbed out and always return success so
    that the setup wizard in the UI auto-completes without user action.
    """

    BACKEND_LLAMA_SERVER = "llama_server"
    BACKEND_LLAMA_CPP = "llama_cpp"

    def __init__(self) -> None:
        self.url: str = os.environ.get("LLAMA_SERVER_URL", LLAMA_SERVER_URL)
        self._backend_type: str = os.environ.get(
            "INFINITY_ARCADE_BACKEND", self.BACKEND_LLAMA_SERVER
        )
        self._llama_cpp_instance = None

        if self._backend_type == self.BACKEND_LLAMA_CPP:
            self._init_llama_cpp()

    # ------------------------------------------------------------------
    # llama-cpp-python direct loading
    # ------------------------------------------------------------------

    def _init_llama_cpp(self) -> None:
        """Load a GGUF model directly using llama-cpp-python."""
        model_path = os.environ.get("INFINITY_ARCADE_MODEL_PATH", DEFAULT_MODEL_NAME)
        try:
            # pylint: disable=import-outside-toplevel
            from llama_cpp import Llama  # type: ignore

            n_ctx = int(os.environ.get("LLAMA_N_CTX", "8192"))
            n_gpu_layers = int(os.environ.get("LLAMA_N_GPU_LAYERS", "-1"))
            logger.info(
                f"Loading GGUF model: {model_path}  "
                f"(n_ctx={n_ctx}, n_gpu_layers={n_gpu_layers})"
            )
            self._llama_cpp_instance = Llama(
                model_path=model_path,
                n_ctx=n_ctx,
                n_gpu_layers=n_gpu_layers,
                verbose=False,
            )
            logger.info(f"GGUF model loaded successfully: {model_path}")
        except ImportError as exc:
            raise ImportError(
                "llama-cpp-python is not installed. "
                "Install it with:  pip install llama-cpp-python"
            ) from exc
        except Exception as exc:
            raise RuntimeError(
                f"Failed to load GGUF model '{model_path}': {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Public properties
    # ------------------------------------------------------------------

    @property
    def backend_type(self) -> str:
        """Either 'llama_server' or 'llama_cpp'."""
        return self._backend_type

    @property
    def llama_cpp_instance(self):
        """The loaded Llama instance (only set when backend_type == 'llama_cpp')."""
        return self._llama_cpp_instance

    # ------------------------------------------------------------------
    # Health / connectivity checks
    # ------------------------------------------------------------------

    async def check_lemonade_server_api(self) -> bool:
        """Return True if the LLM backend is reachable / ready."""
        if self._backend_type == self.BACKEND_LLAMA_CPP:
            return self._llama_cpp_instance is not None

        # Try llama-server /health, fall back to /v1/models
        async with httpx.AsyncClient(timeout=5.0) as client:
            for path in ("/health", "/v1/models"):
                try:
                    resp = await client.get(f"{self.url}{path}")
                    if resp.status_code == 200:
                        return True
                except Exception:
                    pass
        return False

    async def check_lemonade_server_version(self) -> dict:
        """Stub – always reports 'installed and compatible'."""
        return {
            "installed": True,
            "version": "local",
            "compatible": True,
            "required_version": "local",
        }

    async def check_lemonade_server_running(self) -> bool:
        """Return True when the backend is available."""
        if self._backend_type == self.BACKEND_LLAMA_CPP:
            return self._llama_cpp_instance is not None
        return await self.check_lemonade_server_api()

    async def start_lemonade_server(self) -> dict:
        """Stub – the user is responsible for starting llama-server."""
        return {"success": True, "message": "Using local LLM backend"}

    # ------------------------------------------------------------------
    # Model management (all stubs – no download / install needed)
    # ------------------------------------------------------------------

    async def select_model_for_hardware(
        self, cache_dir: str = ""
    ) -> Tuple[str, Optional[float]]:
        """Return the configured model name without any hardware detection."""
        return DEFAULT_MODEL_NAME, None

    async def check_model_installed(self, model_name: str) -> dict:
        return {"installed": True, "model_name": model_name}

    async def check_model_loaded(self, model_name: str) -> dict:
        return {
            "loaded": True,
            "model_name": model_name,
            "current_model": model_name,
        }

    async def install_model(self, model_name: str) -> dict:
        return {
            "success": True,
            "message": "No model installation needed for local backend",
        }

    async def load_model(self, model_name: str) -> dict:
        return {
            "success": True,
            "message": "Model is already available in local backend",
        }

    async def download_and_install_lemonade_server(self) -> dict:
        return {
            "success": True,
            "message": "No server installation needed for local backend",
        }

    # ------------------------------------------------------------------
    # Misc utilities
    # ------------------------------------------------------------------

    def is_pyinstaller_environment(self) -> bool:
        return getattr(sys, "frozen", False)

    def refresh_environment(self) -> None:
        """No-op for local backend."""

    def reset_server_state(self) -> None:
        """No-op for local backend."""
