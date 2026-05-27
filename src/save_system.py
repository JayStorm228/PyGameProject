# ROOT/src/save_system.py
import os
import json
from typing import List, Dict, Any, Optional
import logging
# Импорты бизнес-логики из пакета src
from src.player import Player, PrimaryStats
from src.cards import Card, CardRegistry

class SaveSystem:
    """
    Класс управления сохранениями. Отвечает за запись состояния
    персонажа, его колоды и уровня башни в JSON-файл и их загрузку [1].
    """
    def __init__(self, saves_dir: str = "saves", logger: Optional[logging.Logger] = None):
        self.saves_dir = saves_dir
        # Если логгер не передан, используем заглушку NullLogger во избежание ошибок
        self.logger = logger or logging.getLogger("null_logger")
        self._ensure_saves_directory()

    def _ensure_saves_directory(self) -> None:
        """Гарантирует существование папки для сохранений."""
        if not os.path.exists(self.saves_dir):
            os.makedirs(self.saves_dir)

    def get_save_filepath(self, filename: str) -> str:
        """Возвращает полный путь к файлу сохранения."""
        return os.path.join(self.saves_dir, filename)

    def save_game(self, player: Player, deck: List[Card], tower_level: int, filename: str = "save_game.json") -> bool:
        """
        Сериализует текущий прогресс в JSON-файл [1].
        Возвращает True в случае успеха.
        """
        try:
            # 1. Сериализация характеристик персонажа
            stats_data = {
                "strength": player.stats.strength,
                "agility": player.stats.agility,
                "intelligence": player.stats.intelligence,
                "wisdom": player.stats.wisdom
            }

            # 2. Сериализация самого персонажа (включая текущие HP/MP)
            player_data = {
                "name": player.name,
                "hp": player.hp,
                "mp": player.mp,
                "stats": stats_data
            }

            # 3. Сериализация колоды (сохраняем только ID карты и её уровень) [1]
            deck_data = []
            for card in deck:
                deck_data.append({
                    "id": card.id,
                    "level": card.level
                })

            # Сборка финального пакета данных
            save_payload = {
                "tower_level": tower_level,
                "player": player_data,
                "deck": deck_data
            }

            filepath = self.get_save_filepath(filename)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(save_payload, f, indent=4, ensure_ascii=False)
                        # Запись успешного действия в логгер
            self.logger.info(f"Игра успешно сохранена в файл: {filepath}")
            return True


        except Exception as e:
            # На следующем шаге здесь будет вызываться логгер ошибок
            self.logger.error(f"Критическая ошибка при записи сохранения {filename}: {e}", exc_info=True)
            return False

    def load_game(self, registry: CardRegistry, filename: str = "save_game.json") -> Optional[Dict[str, Any]]:
        """
        Читает JSON-файл и воссоздает объекты игрока и его колоды [1].
        Возвращает словарь с восстановленным состоянием или None при ошибке/отсутствии файла.
        """
        filepath = self.get_save_filepath(filename)
        if not os.path.exists(filepath):
            return None

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                payload = json.load(f)

            # 1. Воссоздание объекта Player
            player_payload = payload["player"]
            stats_payload = player_payload["stats"]

            stats = PrimaryStats(
                strength=stats_payload["strength"],
                agility=stats_payload["agility"],
                intelligence=stats_payload["intelligence"],
                wisdom=stats_payload["wisdom"]
            )

            player = Player(name=player_payload["name"], stats=stats)
            # Принудительно восстанавливаем текущие HP и MP из сохранения
            player.hp = min(player_payload["hp"], player.max_hp)
            player.mp = min(player_payload["mp"], player.max_mp)

            # 2. Воссоздание колоды с помощью CardRegistry (Фабрики) [1]
            deck: List[Card] = []
            for card_info in payload["deck"]:
                card_instance = registry.create_card(card_info["id"], level=card_info["level"])
                if card_instance:
                    deck.append(card_instance)

            return {
                "player": player,
                "deck": deck,
                "tower_level": payload["tower_level"]
            }

        except Exception as e:
            # На следующем шаге здесь будет вызываться логгер ошибок
            print(f"[SaveSystem] Ошибка загрузки: {e}")
            return None
