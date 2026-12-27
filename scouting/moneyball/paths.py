"""Where the game, the saves and the generated data live."""

from __future__ import annotations

from pathlib import Path

SCOUTING_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = SCOUTING_DIR.parent
SEASONS_DIR = SCOUTING_DIR / "seasons"
APP_DATA_DIR = SCOUTING_DIR / "app" / "data"
DEFAULT_GAMES_DIR = Path.home() / "Library/Application Support/Sports Interactive/Football Manager 27/games"
DEFAULT_FM27_INSTALL_DIR = (
    Path.home() / "Library/Application Support/Steam/steamapps/common/Football Manager 27"
)
USER_LNC_DIR = Path.home() / "Library/Application Support/Sports Interactive/Football Manager 27/lnc"
