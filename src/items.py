# ROOT/src/items.py
import json
import logging
from typing import Dict, Any, Optional

class Item:
    """Базовый класс предмета (SOLID: Open/Closed Principle) [1]."""
    def __init__(self, item_id: str, data: Dict[str, Any], logger: Optional[logging.Logger] = None):
        self.id = item_id
        self.name = data["name"]
        self.type = data["type"]  # "consumable", "weapon", "armor"
        self.description = data.get("description", "")
        self.logger = logger or logging.getLogger("null_logger")


class Consumable(Item):
    """Класс расходных предметов (зелья) [1]."""
    def __init__(self, item_id: str, data: Dict[str, Any], logger: Optional[logging.Logger] = None):
        super().__init__(item_id, data, logger)
        self.effect = data.get("effect", "")
        self.value = data.get("value", 0)

    def use(self, player) -> bool:
        """Применяет лечебный эффект к игроку [1]."""
        if self.effect == "heal_hp":
            if player.hp >= player.max_hp:
                self.logger.info(f"Здоровье {player.name} уже на максимуме.")
                return False
            old_hp = player.hp
            player.hp = min(player.max_hp, player.hp + self.value)
            self.logger.info(f"{player.name} выпивает {self.name}. HP: {old_hp} -> {player.hp}")
            return True

        elif self.effect == "heal_mp":
            if player.mp >= player.max_mp:
                self.logger.info(f"Мана {player.name} уже на максимуме.")
                return False
            old_mp = player.mp
            player.mp = min(player.max_mp, player.mp + self.value)
            self.logger.info(f"{player.name} выпивает {self.name}. MP: {old_mp} -> {player.mp}")
            return True

        return False


class Equipment(Item):
    """Класс экипируемого снаряжения (оружие или броня) [1]."""
    def __init__(self, item_id: str, data: Dict[str, Any], logger: Optional[logging.Logger] = None):
        super().__init__(item_id, data, logger)
        # Набор числовых модификаторов (например: {"strength": 3})
        self.modifiers: Dict[str, int] = data.get("modifiers", {})


class ItemRegistry:
    """Реестр и фабрика создания предметов из JSON-файла [1]."""
    def __init__(self, json_path: str, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger("null_logger")
        self._templates = self._load_templates(json_path)

    def _load_templates(self, json_path: str) -> Dict[str, Dict[str, Any]]:
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            err_msg = f"Критическая ошибка при загрузке реестра предметов из {json_path}: {e}"
            self.logger.error(err_msg)
            raise RuntimeError(err_msg)

    def create_item(self, item_id: str) -> Optional[Item]:
        """Инстанцирует предмет соответствующего класса по ID."""
        if item_id not in self._templates:
            self.logger.warning(f"Запрос на создание неизвестного предмета с ID: '{item_id}'")
            return None

        data = self._templates[item_id]
        itype = data["type"]

        if itype == "consumable":
            return Consumable(item_id, data, logger=self.logger)
        elif itype in ["weapon", "armor"]:
            return Equipment(item_id, data, logger=self.logger)
        return Item(item_id, data, logger=self.logger)
