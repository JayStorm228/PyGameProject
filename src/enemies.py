# ROOT/src/enemies.py
import logging
import random
from abc import ABC, abstractmethod
from typing import Tuple, List, Optional, Any

class BaseEnemy(ABC):
    """
    Абстрактный базовый класс для противников.
    Инкапсулирует характеристики, скейлинг от этажа башни и логику экипировки/лута [1].
    """
    def __init__(self, name: str, x: int, y: int, base_hp: int, base_ap: int, base_damage: int, movement_ap_cost: int, tower_level: int = 1, logger: Optional[logging.Logger] = None):
        self.name = name
        self.x = x
        self.y = y
        self.base_hp = base_hp
        self.base_damage = base_damage
        self.tower_level = tower_level
        self.logger = logger or logging.getLogger("null_logger")

        # Слоты экипировки врагов [1]
        self.equipped_weapon: Optional[Any] = None
        self.equipped_armor: Optional[Any] = None
        self.loot_drop_chance = 0.40  # 40% шанс выпадения предметов [1]

        # Расчет характеристик с учетом скейлинга этажа
        self.max_hp = base_hp + (tower_level - 1) * 8
        self.hp = self.max_hp
        self.max_ap = base_ap
        self.ap = self.max_ap
        self.movement_ap_cost = movement_ap_cost

        self.logger.debug(
            f"Спавн {self.name} (Этаж {self.tower_level}): "
            f"HP={self.hp}/{self.max_hp}, базовый урон={self.base_damage}"
        )

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    @property
    def armor(self) -> float:
        """Вычисляет броню врага на основе уровня и надетого доспеха [1]."""
        base_armor = (self.tower_level - 1) * 1.5
        equip_armor = 0
        # Безопасное чтение модификаторов через утиную типизацию (без циклического импорта)
        if self.equipped_armor and hasattr(self.equipped_armor, "modifiers"):
            equip_armor += self.equipped_armor.modifiers.get("armor", 0)
        return base_armor + equip_armor

    def get_attack_damage(self) -> int:
        """Вычисляет итоговый наносимый урон с учетом скейлинга этажа и оружия [1]."""
        scaled_dmg = self.base_damage + (self.tower_level - 1) * 2
        weapon_bonus = 0
        if self.equipped_weapon and hasattr(self.equipped_weapon, "modifiers"):
            # Оружие добавляет к урону бонусы силы или ловкости
            weapon_bonus += self.equipped_weapon.modifiers.get("strength", 0)
            weapon_bonus += self.equipped_weapon.modifiers.get("agility", 0)
        return int(round(scaled_dmg + weapon_bonus))

    def equip_item(self, item: Any) -> None:
        """Надевает на врага вещь (оружие или броню) [1]."""
        if not item:
            return
        if getattr(item, "type", None) == "weapon":
            self.equipped_weapon = item
            self.logger.debug(f"Враг {self.name} взял в руки: {item.name}")
        elif getattr(item, "type", None) == "armor":
            self.equipped_armor = item
            self.logger.debug(f"Враг {self.name} надел: {item.name}")

    def get_loot_drop(self) -> Optional[str]:
        """Случайно определяет предмет для выпадения при смерти [1]."""
        if random.random() < self.loot_drop_chance:
            possible_drops = []
            if self.equipped_weapon:
                possible_drops.append(self.equipped_weapon.id)
            if self.equipped_armor:
                possible_drops.append(self.equipped_armor.id)
            # В пул всегда подмешиваются расходники
            possible_drops.extend(["health_potion", "mana_potion", "elixir_of_life"])
            return random.choice(possible_drops)
        return None

    def take_damage(self, amount: int) -> None:
        old_hp = self.hp
        self.hp = max(0, self.hp - amount)
        self.logger.info(f"{self.name} получил {amount} урона: {old_hp} -> {self.hp}")
        if self.hp == 0 and old_hp > 0:
            self.logger.info(f"{self.name} погиб.")

    def reset_ap(self) -> None:
        self.ap = self.max_ap

    def move_to(self, new_x: int, new_y: int) -> bool:
        dx = abs(new_x - self.x)
        dy = abs(new_y - self.y)
        if (dx == 1 and dy == 0) or (dx == 0 and dy == 1):
            if self.ap >= self.movement_ap_cost:
                self.ap -= self.movement_ap_cost
                self.x = new_x
                self.y = new_y
                return True
        return False

    def _get_next_step_towards(self, target: Tuple[int, int], walkable_grid: List[List[bool]]) -> Tuple[int, int]:
        target_x, target_y = target
        best_step = (self.x, self.y)
        best_dist = abs(self.x - target_x) + abs(self.y - target_y)

        directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        grid_height = len(walkable_grid)
        grid_width = len(walkable_grid[0]) if grid_height > 0 else 0

        for dx, dy in directions:
            nx, ny = self.x + dx, self.y + dy
            if 0 <= nx < grid_width and 0 <= ny < grid_height:
                if walkable_grid[ny][nx]:
                    dist = abs(nx - target_x) + abs(ny - target_y)
                    if dist < best_dist:
                        best_dist = dist
                        best_step = (nx, ny)
        return best_step

    @abstractmethod
    def make_turn(self, player_pos: Tuple[int, int], walkable_grid: List[List[bool]]) -> List[str]:
        pass


class Goblin(BaseEnemy):
    def __init__(self, x: int, y: int, tower_level: int = 1, logger: Optional[logging.Logger] = None):
        super().__init__(name="Goblin", x=x, y=y, base_hp=20, base_ap=3, base_damage=4, movement_ap_cost=1, tower_level=tower_level, logger=logger)

    def make_turn(self, player_pos: Tuple[int, int], walkable_grid: List[List[bool]]) -> List[str]:
        actions = []
        while self.ap >= self.movement_ap_cost:
            dist = abs(self.x - player_pos[0]) + abs(self.y - player_pos[1])
            if dist <= 1:
                actions.append(f"{self.name} bites Player!")
                self.ap = 0
                break
            next_step = self._get_next_step_towards(player_pos, walkable_grid)
            if next_step == (self.x, self.y):
                break
            if self.move_to(next_step[0], next_step[1]):
                actions.append(f"{self.name} moved to ({self.x}, {self.y})")
            else:
                break
        return actions


class Orc(BaseEnemy):
    def __init__(self, x: int, y: int, tower_level: int = 1, logger: Optional[logging.Logger] = None):
        super().__init__(name="Orc", x=x, y=y, base_hp=50, base_ap=4, base_damage=7, movement_ap_cost=2, tower_level=tower_level, logger=logger)

    def make_turn(self, player_pos: Tuple[int, int], walkable_grid: List[List[bool]]) -> List[str]:
        actions = []
        while self.ap >= self.movement_ap_cost:
            dist = abs(self.x - player_pos[0]) + abs(self.y - player_pos[1])
            if dist <= 1:
                actions.append(f"{self.name} heavily smashes Player!")
                self.ap = 0
                break
            next_step = self._get_next_step_towards(player_pos, walkable_grid)
            if next_step == (self.x, self.y):
                break
            if self.move_to(next_step[0], next_step[1]):
                actions.append(f"{self.name} slowly moved to ({self.x}, {self.y})")
            else:
                break
        return actions
