# ROOT/game/assets.py
import logging
from typing import Dict, Tuple, Optional
import pygame

class AssetManager:
    """
    Класс управления игровыми ресурсами.
    Генерирует все текстуры и иконки процедурно в памяти без скачивания файлов [1].
    """
    def __init__(self, assets_dir: str = "assets", logger: Optional[logging.Logger] = None):
        self.assets_dir = assets_dir
        self.logger = logger or logging.getLogger("null_logger")
        self._image_cache: Dict[str, pygame.Surface] = {}

    def _optimize_surface(self, surface: pygame.Surface) -> pygame.Surface:
        if pygame.display.get_init() and pygame.display.get_surface() is not None:
            return surface.convert_alpha()
        return surface

    def _generate_procedural_surface(self, name: str, size: Tuple[int, int]) -> pygame.Surface:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        w, h = size
        dark_bg = (25, 25, 30)

        if name == "menu_bg.png":
            for y in range(h):
                ratio = y / h
                color = (int(15 * (1 - ratio) + 5 * ratio), int(15 * (1 - ratio) + 5 * ratio), int(25 * (1 - ratio) + 10 * ratio))
                pygame.draw.line(surf, color, (0, y), (w, y))
            pygame.draw.rect(surf, (218, 165, 32), (0, 0, w, h), 4)

        elif name == "floor.png":
            surf.fill((40, 40, 45))
            pygame.draw.rect(surf, (30, 30, 32), (0, 0, w, h), 1)
            pygame.draw.line(surf, (20, 20, 22), (2, 2), (w-2, h-2), 1)

        elif name == "wall.png":
            surf.fill((15, 15, 18))
            pygame.draw.rect(surf, (5, 5, 8), (0, 0, w, h), 2)
            pygame.draw.line(surf, (5, 5, 8), (0, h//2), (w, h//2), 2)
            pygame.draw.line(surf, (5, 5, 8), (w//2, 0), (w//2, h//2), 2)

        elif name == "strike.png":
            surf.fill(dark_bg)
            pygame.draw.line(surf, (200, 50, 50), (w//4, h-h//4), (w-w//4, h//4), 6)
            pygame.draw.line(surf, (255, 255, 255), (w//4, h-h//4), (w-w//4, h//4), 2)

        elif name == "guard.png":
            surf.fill(dark_bg)
            points = [(w//2, h//6), (w-w//4, h//4), (w-w//4, h-h//3), (w//2, h-h//6), (w//4, h-h//3), (w//4, h//4)]
            pygame.draw.polygon(surf, (50, 100, 200), points)
            pygame.draw.polygon(surf, (255, 255, 255), points, 2)

        elif name == "fireball.png":
            surf.fill(dark_bg)
            pygame.draw.circle(surf, (230, 100, 20), (w//2, h//2), w//3)
            pygame.draw.circle(surf, (255, 215, 0), (w//2, h//2), w//5)

        elif name == "poison_sting.png":
            surf.fill(dark_bg)
            pygame.draw.polygon(surf, (50, 180, 50), [(w//2, h-h//4), (w//2 - 6, h//4), (w//2 + 6, h//4)])

        elif name == "divine_shield.png":
            surf.fill(dark_bg)
            pygame.draw.circle(surf, (255, 215, 0), (w//2, h//2), w//3, 4)

        elif name == "arcane_missiles.png":
            surf.fill(dark_bg)
            pygame.draw.circle(surf, (150, 50, 220), (w//2, h//2), w//4)

        elif name == "cleave.png":
            surf.fill(dark_bg)
            pygame.draw.arc(surf, (200, 200, 220), (w//6, h//6, 2*w//3, 2*h//3), 0.5, 3.5, 4)

        elif name in ["health_potion.png", "mana_potion.png", "elixir_of_life.png"]:
            color = (180, 20, 20) if "health" in name else ((20, 50, 180) if "mana" in name else (120, 20, 150))
            pygame.draw.rect(surf, color, (w//3, h//3, w//3, h//2))
            pygame.draw.rect(surf, (255, 255, 255), (w//3, h//3, w//3, h//2), 2)
            pygame.draw.rect(surf, (130, 80, 30), (w//2 - 4, h//3 - 8, 8, 8))

        elif name in ["iron_sword.png", "steel_dagger.png", "wizard_staff.png", "sacred_mace.png"]:
            pygame.draw.line(surf, (180, 180, 180), (w//4, h-h//4), (w-w//4, h//4), 4)
            pygame.draw.circle(surf, (218, 165, 32), (w-w//4, h//4), 6)

        elif name in ["leather_armor.png", "steel_breastplate.png", "mage_robe.png"]:
            color = (139, 69, 19) if "leather" in name else ((140, 140, 150) if "steel" in name else (100, 50, 150))
            pygame.draw.rect(surf, color, (w//4, h//4, w//2, h//2))
            pygame.draw.rect(surf, (255, 255, 255), (w//4, h//4, w//2, h//2), 2)
        else:
            surf.fill((255, 0, 255))
            pygame.draw.rect(surf, (0, 0, 0), surf.get_rect(), 2)

        return self._optimize_surface(surf)

    def get_image(self, name: str, size: Tuple[int, int] = (64, 64), url: Optional[str] = None) -> pygame.Surface:
        cache_key = f"{name}_{size[0]}x{size[1]}"
        if cache_key in self._image_cache:
            return self._image_cache[cache_key]

        surface = self._generate_procedural_surface(name, size)
        self._image_cache[cache_key] = surface
        return surface
