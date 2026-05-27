# ROOT/src/cards.py
import json
import copy
import logging
from typing import Dict, Any, Optional

class Card:
    """
    Класс карты игрока. Содержит логику расчета масштабирования
    характеристик и слияния дубликатов. Интегрирован с системой логирования [1].
    """
    def __init__(self, card_id: str, data: Dict[str, Any], level: int = 1, logger: Optional[logging.Logger] = None):
        self.id = card_id
        self.name = data["name"]
        self.type = data["type"]
        self.cost_ap = data["cost_ap"]
        self.cost_mp = data["cost_mp"]

        self.level = level
        self._base_value_template = data["base_value"]
        self._scaling_template = data.get("scaling", {})
        self._upgrade_bonus = data.get("upgrade_bonus", {})

        # Инъекция зависимости логгера [1]
        self.logger = logger or logging.getLogger("null_logger")

        # Динамические параметры, зависящие от уровня
        self.base_value = 0.0
        self.scaling: Dict[str, float] = {}

        self._recalculate_level_stats()

    def _recalculate_level_stats(self) -> None:
        """Перерасчет базовых значений карты на основе её текущего уровня."""
        multiplier = self.level - 1

        upgrade_base = self._upgrade_bonus.get("base_value", 0)
        self.base_value = self._base_value_template + (upgrade_base * multiplier)

        self.scaling = {}
        for stat, base_scale in self._scaling_template.items():
            upgrade_scale = self._upgrade_bonus.get("scaling", {}).get(stat, 0.0)
            self.scaling[stat] = base_scale + (upgrade_scale * multiplier)

        self.logger.debug(
            f"Пересчитаны статы карты '{self.name}' (ID: {self.id}) для уровня {self.level}: "
            f"базовое значение={self.base_value}, масштабирование={self.scaling}"
        )

    def get_effective_value(self, entity_stats) -> float:
        """
        Рассчитывает итоговое значение карты на основе характеристик существа.
        Использует утиную типизацию / внедрение зависимостей для слабой связности [1].
        """
        value = self.base_value
        for stat, multiplier in self.scaling.items():
            if hasattr(entity_stats, stat):
                stat_val = getattr(entity_stats, stat)
                value += stat_val * multiplier
        return value

    def upgrade_with_duplicate(self, duplicate: 'Card') -> bool:
        """
        Повышает уровень текущей карты при слиянии с идентичной картой.
        Возвращает True в случае успешного слияния [1].
        """
        if self.id != duplicate.id:
            self.logger.warning(
                f"Попытка слияния несовпадающих карт: "
                f"исходная '{self.id}' (уровень {self.level}) и дубликат '{duplicate.id}'"
            )
            return False

        old_level = self.level
        self.level += 1
        self._recalculate_level_stats()

        self.logger.info(
            f"Карта '{self.name}' (ID: {self.id}) успешно улучшена: "
            f"уровень {old_level} -> {self.level}."
        )
        return True


class CardRegistry:
    """
    Фабрика и реестр для загрузки карт из внешнего конфигурационного файла [1].
    """
    def __init__(self, json_path: str, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger("null_logger")
        self._templates = self._load_templates(json_path)

    def _load_templates(self, json_path: str) -> Dict[str, Dict[str, Any]]:
        """Загружает шаблоны карт из указанного JSON-файла [1]."""
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.logger.info(
                f"Реестр карт успешно загружен из {json_path}. "
                f"Зарегистрировано шаблонов карт: {len(data)}"
            )
            return data
        except (FileNotFoundError, json.JSONDecodeError) as e:
            err_msg = f"Критическая ошибка при загрузке реестра карт из {json_path}: {e}"
            self.logger.error(err_msg)
            raise RuntimeError(err_msg)

    def create_card(self, card_id: str, level: int = 1) -> Optional[Card]:
        """Возвращает изолированную копию карты по её ID."""
        if card_id not in self._templates:
            self.logger.warning(f"Запрос на создание несуществующей карты с ID: '{card_id}'")
            return None

        card_data = copy.deepcopy(self._templates[card_id])
        # Передаем логгер реестра создаваемому экземпляру карты
        return Card(card_id, card_data, level, logger=self.logger)
