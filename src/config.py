# ROOT/src/config.py
import os

# Автоматическое определение корневой папки
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(CURRENT_DIR) in ["src", "game"]:
    ROOT_DIR = os.path.dirname(CURRENT_DIR)
else:
    ROOT_DIR = CURRENT_DIR

SRC_DIR = os.path.join(ROOT_DIR, "src")
GAME_DIR = os.path.join(ROOT_DIR, "game")
ASSETS_DIR = os.path.join(ROOT_DIR, "assets")
LOGS_DIR = os.path.join(ROOT_DIR, "logs")
SAVES_DIR = os.path.join(ROOT_DIR, "saves")

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Список названий необходимых ассетов
ASSET_NAMES = [
    "strike.png", "guard.png", "fireball.png", "poison_sting.png", "divine_shield.png",
    "arcane_missiles.png", "cleave.png", "health_potion.png", "mana_potion.png", "elixir_of_life.png",
    "iron_sword.png", "steel_dagger.png", "wizard_staff.png", "sacred_mace.png", "leather_armor.png",
    "steel_breastplate.png", "mage_robe.png", "floor.png", "wall.png", "menu_bg.png"
]
