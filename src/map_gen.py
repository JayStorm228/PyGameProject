# ROOT/src/map_gen.py
import logging
import random
from typing import List, Tuple, Dict, Optional, Any

class GameMap:
    """
    Класс сетки карты (Dungeon Floor).
    Хранит информацию о проходимости клеток, расположении лута, врагов и лестницы вниз.
    Поддерживает как фиксированную, так и процедурную генерацию этажа [1].
    """
    def __init__(self, width: int, height: int, logger: Optional[logging.Logger] = None):
        self.width = width
        self.height = height
        # Инициализация сетки стенами (False - стена, True - пол)
        self.grid = [[False for _ in range(width)] for _ in range(height)]
        self.rooms: List[Tuple[int, int, int, int]] = []  # Список комнат: (x, y, w, h)
        self.loot: Dict[Tuple[int, int], str] = {}  # Координаты -> ID предмета
        self.enemy_positions: List[Tuple[int, int]] = []  # Позиции вражеских групп на карте
        self.stairs_down: Optional[Tuple[int, int]] = None

        # Инъекция зависимости логгера [1]
        self.logger = logger or logging.getLogger("null_logger")
        self.logger.debug(f"Создана сетка пустой карты размером {width}x{height}.")

    def _carve_room(self, room: Tuple[int, int, int, int]) -> None:
        """Прорезает комнату в сетке стен."""
        rx, ry, rw, rh = room
        for y in range(ry, ry + rh):
            for x in range(rx, rx + rw):
                if 0 <= x < self.width and 0 <= y < self.height:
                    self.grid[y][x] = True

    def _rooms_overlap(self, r1: Tuple[int, int, int, int], r2: Tuple[int, int, int, int], padding: int = 1) -> bool:
        """Проверяет, пересекаются ли две комнаты с учетом небольшого отступа."""
        x1, y1, w1, h1 = r1
        x2, y2, w2, h2 = r2
        return (x1 - padding < x2 + w2 and x1 + w1 + padding > x2 and
                y1 - padding < y2 + h2 and y1 + h1 + padding > y2)

    def _create_h_tunnel(self, x1: int, x2: int, y: int) -> None:
        """Копает горизонтальный тоннель в сетке."""
        for x in range(min(x1, x2), max(x1, x2) + 1):
            if 0 <= x < self.width and 0 <= y < self.height:
                self.grid[y][x] = True

    def _create_v_tunnel(self, y1: int, y2: int, x: int) -> None:
        """Копает вертикальный тоннель в сетке."""
        for y in range(min(y1, y2), max(y1, y2) + 1):
            if 0 <= x < self.width and 0 <= y < self.height:
                self.grid[y][x] = True

    def generate_fixed_floor(self) -> None:
        """Создает детерминированную карту из двух комнат и коридора (для стабильных тестов коллизий) [1]."""
        self.logger.info("Запущена генерация фиксированного шаблона этажа...")
        self.grid = [[False for _ in range(self.width)] for _ in range(self.height)]
        self.rooms.clear()
        self.loot.clear()
        self.enemy_positions.clear()

        # Комната 1 (левая)
        r1 = (1, 1, 3, 3)
        self._carve_room(r1)
        self.rooms.append(r1)

        # Комната 2 (правая)
        r2 = (6, 1, 3, 3)
        self._carve_room(r2)
        self.rooms.append(r2)

        # Соединяющий коридор по Y=2
        for x in range(4, 6):
            self.grid[2][x] = True

        self.loot[(7, 2)] = "health_potion"
        self.enemy_positions.append((6, 2))
        self.stairs_down = (8, 2)
        self.logger.info("Генерация фиксированного шаблона успешно завершена.")

    def generate_procedural_floor(self, num_rooms: int = 4, min_size: int = 3, max_size: int = 5) -> None:
        """
        Генерирует случайный этаж с изолированными комнатами, соединенными коридорами [1].
        Случайно расставляет врагов, сундуки и лестницу вниз [1].
        """
        self.logger.info(f"Запущена процедурная генерация лабиринта (запрос комнат: {num_rooms})...")
        self.grid = [[False for _ in range(self.width)] for _ in range(self.height)]
        self.rooms.clear()
        self.loot.clear()
        self.enemy_positions.clear()

        attempts = 0
        # Ограничиваем цикл попыток для предотвращения зависания при переполнении карты
        while len(self.rooms) < num_rooms and attempts < 150:
            attempts += 1
            w = random.randint(min_size, max_size)
            h = random.randint(min_size, max_size)
            x = random.randint(1, self.width - w - 1)
            y = random.randint(1, self.height - h - 1)

            new_room = (x, y, w, h)

            # Проверяем пересечение с уже созданными комнатами
            overlap = False
            for other in self.rooms:
                if self._rooms_overlap(new_room, other):
                    overlap = True
                    break

            if not overlap:
                self._carve_room(new_room)

                # Если это не первая комната — соединяем её тоннелем с предыдущей
                if len(self.rooms) > 0:
                    prev_x = self.rooms[-1][0] + self.rooms[-1][2] // 2
                    prev_y = self.rooms[-1][1] + self.rooms[-1][3] // 2
                    curr_x = x + w // 2
                    curr_y = y + h // 2

                    # Случайно выбираем направление изгиба тоннеля (Г-образный коридор)
                    if random.random() < 0.5:
                        self._create_h_tunnel(prev_x, curr_x, prev_y)
                        self._create_v_tunnel(prev_y, curr_y, curr_x)
                    else:
                        self._create_v_tunnel(prev_y, curr_y, prev_x)
                        self._create_h_tunnel(prev_x, curr_x, curr_y)

                self.rooms.append(new_room)
                self.logger.debug(f"Успешно сгенерирована комната {len(self.rooms)}: {new_room}")

        # 1. Размещаем лестницу вниз в центре самой последней сгенерированной комнаты
        if self.rooms:
            lx, ly, lw, lh = self.rooms[-1]
            self.stairs_down = (lx + lw // 2, ly + lh // 2)

        # 2. Процедурно спавним сундуки и врагов (начиная со второй комнаты, чтобы не пугать игрока на старте) [1]
        for idx, (rx, ry, rw, rh) in enumerate(self.rooms[1:], start=2):
            # Шанс 60% спавна сундука в комнате
            if random.random() < 0.6:
                lx = random.randint(rx, rx + rw - 1)
                ly = random.randint(ry, ry + rh - 1)
                # Временно спавним базовые предметы
                self.loot[(lx, ly)] = random.choice(["health_potion", "iron_sword"])
                self.logger.debug(f"Процедурно спавним сундук на ({lx}, {ly}) в комнате {idx}")

            # Шанс 75% спавна вражеской группы в комнате
            if random.random() < 0.75:
                ex = random.randint(rx, rx + rw - 1)
                ey = random.randint(ry, ry + rh - 1)
                # Исключаем наложение на сундук или лестницу
                if (ex, ey) not in self.loot and (ex, ey) != self.stairs_down:
                    self.enemy_positions.append((ex, ey))
                    self.logger.debug(f"Процедурно спавним врага на ({ex}, {ey}) в комнате {idx}")

        self.logger.info(
            f"Процедурная генерация завершена. Создано комнат: {len(self.rooms)}/{num_rooms}. "
            f"Размещено сундуков: {len(self.loot)}, Врагов: {len(self.enemy_positions)}"
        )


class MapManager:
    """
    Управляет процессом исследования, передвижением игрока и ИИ врагов,
    а также обрабатывает триггеры взаимодействия с объектами.
    """
    def __init__(self, game_map: GameMap, player, logger: Optional[logging.Logger] = None):
        self.game_map = game_map
        self.player = player
        self.player_x = 0
        self.player_y = 0

        self.logger = (logger
                       or getattr(player, "logger", None)
                       or getattr(game_map, "logger", None)
                       or logging.getLogger("null_logger"))

        # Размещаем игрока строго в центре ПЕРВОЙ сгенерированной комнаты
        if game_map.rooms:
            rx, ry, rw, rh = game_map.rooms[0]
            self.player_x = rx + rw // 2
            self.player_y = ry + rh // 2
            self.logger.info(f"Игрок '{self.player.name}' успешно размещен на карте в координатах ({self.player_x}, {self.player_y})")
        else:
            self.logger.warning("Не удалось автоматически разместить игрока: на карте отсутствуют комнаты.")

    def move_player(self, dx: int, dy: int) -> Tuple[bool, Optional[str]]:
        """Пытается переместить игрока на указанное смещение [1]."""
        if self.player.ap < 1:
            self.logger.info(f"Движение '{self.player.name}' отклонено: недостаточно ОД. Текущие ОД: {self.player.ap}")
            return False, "no_ap"

        new_x = self.player_x + dx
        new_y = self.player_y + dy

        if not (0 <= new_x < self.game_map.width and 0 <= new_y < self.game_map.height):
            return False, None

        if not self.game_map.grid[new_y][new_x]:
            return False, None

        self.player.ap -= 1
        old_x, old_y = self.player_x, self.player_y
        self.player_x = new_x
        self.player_y = new_y

        self.logger.info(
            f"[Движение] {self.player.name}: ({old_x}, {old_y}) -> ({self.player_x}, {self.player_y}). "
            f"Осталось ОД: {self.player.ap}."
        )

        pos = (self.player_x, self.player_y)

        if pos in self.game_map.enemy_positions:
            return True, "combat_start"

        if pos in self.game_map.loot:
            loot_id = self.game_map.loot.pop(pos)
            return True, f"loot:{loot_id}"

        if pos == self.game_map.stairs_down:
            return True, "stairs_trigger"

        return True, None

    def process_enemy_turns(self, active_enemies: List[Any]) -> List[str]:
        """Обрабатывает ход ИИ всех врагов на этаже [1]."""
        self.logger.info("=== Старт фазы перемещения противников ===")
        logs = []
        walkable = [row[:] for row in self.game_map.grid]

        for enemy in active_enemies:
            if enemy.is_alive:
                walkable[enemy.y][enemy.x] = False

        player_pos = (self.player_x, self.player_y)
        self.game_map.enemy_positions.clear()

        for enemy in active_enemies:
            if not enemy.is_alive:
                continue

            walkable[enemy.y][enemy.x] = True
            enemy.reset_ap()

            enemy_actions = enemy.make_turn(player_pos, walkable)
            logs.extend(enemy_actions)

            walkable[enemy.y][enemy.x] = False
            self.game_map.enemy_positions.append((enemy.x, enemy.y))

        self.logger.info("=== Завершение фазы перемещения противников ===")
        return logs
