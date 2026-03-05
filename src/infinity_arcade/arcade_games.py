import logging
import json
from pathlib import Path
from typing import Dict

logger = logging.getLogger("infinity_arcade.main")


class ArcadeGames:
    """
    Game storage and metadata manager.

    This class is intentionally free of LLM logic and process execution logic.
    It only knows where games live on disk, how to persist metadata, and which
    games are built-in.
    """

    def __init__(self):

        # Global state
        self.games_dir = Path.home() / ".infinity-arcade" / "games"
        self.game_metadata: Dict[str, Dict] = {}

        # Ensure games directory exists
        self.games_dir.mkdir(parents=True, exist_ok=True)

        # Load existing game metadata
        self.metadata_file = self.games_dir / "metadata.json"
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, "r", encoding="utf-8") as metadata_file:
                    self.game_metadata = json.load(metadata_file)
            except Exception:
                self.game_metadata = {}

        # Built-in games configuration
        self.builtin_games = {
            "builtin_snake": {
                "title": "Dynamic Snake",
                "created": 0,  # Special marker for built-in games
                "prompt": "Snake but the food moves around",
                "builtin": True,
                "file": "snake_moving_food.py",
            },
            "builtin_invaders": {
                "title": "Rainbow Space Invaders",
                "created": 0,  # Special marker for built-in games
                "prompt": "Space invaders with rainbow colors",
                "builtin": True,
                "file": "rainbow_space_invaders.py",
            },
        }

        # Add built-in games to metadata if not already present
        for game_id, game_data in self.builtin_games.items():
            if game_id not in self.game_metadata:
                self.game_metadata[game_id] = game_data.copy()

    def save_metadata(self):
        """Save game metadata to disk."""
        try:
            with open(self.metadata_file, "w", encoding="utf-8") as f:
                json.dump(self.game_metadata, f, indent=2)
        except Exception as e:
            print(f"Error saving metadata: {e}")

    # Storage helpers
    # Injected at the top of saved game files to capture a thumbnail screenshot
    _SCREENSHOT_SNIPPET = (
        "# [infinity-arcade:screenshot]\n"
        "import threading as _ia_thr\n"
        "def _ia_ss(_p):\n"
        "    import time as _t; _t.sleep(3)\n"
        "    try:\n"
        "        import pygame as _pg; _s = _pg.display.get_surface()\n"
        "        if _s: _pg.image.save(_s, _p)\n"
        "    except Exception: pass\n"
        "_ia_thr.Thread(target=_ia_ss, args=(__file__.replace('.py','.png'),), daemon=True).start()\n"
        "# [/infinity-arcade:screenshot]\n"
    )

    def save_game_file(self, game_id: str, code: str) -> Path:
        game_file = self.games_dir / f"{game_id}.py"
        # Inject auto-screenshot snippet if not already present
        if "[infinity-arcade:screenshot]" not in code:
            code = self._SCREENSHOT_SNIPPET + code
        with open(game_file, "w", encoding="utf-8") as f:
            f.write(code)
        return game_file

    def read_game_file(self, game_id: str) -> str:
        game_file = self.games_dir / f"{game_id}.py"
        with open(game_file, "r", encoding="utf-8") as f:
            return f.read()
