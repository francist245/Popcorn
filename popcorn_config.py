from pathlib import Path


WIDTH = 1100
HEIGHT = 800
FPS = 60
FIXED_STEP = 1.0 / FPS

ROUND_SECONDS = {
    "classic": 90,
    "blitz": 75,
    "endless": 90,
    "duos": 90,
    "boss_rush": 75,
    "caramel_showdown": 90,
}

PLAYER_FIRE_SECONDS = 0.25
PLAYER_PROJECTILE_SPEED = 600.0
PLAYER_PROJECTILE_DAMAGE = 8
OPENING_COUNTDOWN_SECONDS = 1.0

MAX_PROJECTILES = 240
MAX_PARTICLES = 320
MAX_SHOCKWAVES = 32
MAX_BOSS_MINIONS = 8

PROFILE_VERSION = 3
DEFAULT_PROFILE_PATH = (
    Path.home() / "AppData" / "Local" / "PopcornBattleRoyale" / "profile.json"
)
CRASH_LOG_PATH = (
    Path.home() / "AppData" / "Local" / "PopcornBattleRoyale" / "crash.log"
)

DEFAULT_SETTINGS = {
    "music_volume": 0.65,
    "sfx_volume": 0.8,
    "reduced_flash": False,
    "reduced_shake": False,
    "high_contrast": False,
}

COSMETIC_UNLOCKS = (
    (100, "Golden Kernel"),
    (300, "Cherry Kernel"),
    (700, "Galaxy Kernel"),
)
