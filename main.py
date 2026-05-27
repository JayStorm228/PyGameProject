# ROOT/main.py
import sys
import os
import pygame
import logging
from typing import Optional, List, Tuple

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "src")))

from src import config
from src.logger import setup_logger
from src.player import Player, PrimaryStats
from src.cards import Card, CardRegistry
from src.enemies import BaseEnemy, Goblin, Orc
from src.combat import CombatSystem
from src.map_gen import GameMap, MapManager
from src.save_system import SaveSystem
from src.items import ItemRegistry, Equipment, Consumable
from game.assets import AssetManager
from game.ui import StatusBar, HandPanel, InventoryPanel, EquipmentPanel
from game.screens import LoadingScreen, MainMenu, Button, CharCreationScreen

class GameState:
    LOADING = "loading"
    MENU = "menu"
    CHARCREATION = "char_creation"
    EXPLORATION = "exploration"
    COMBAT = "combat"
    GAMEOVER = "game_over"


class GameApp:
    def __init__(self, run_loop: bool = True):
        # 1. Инициализация движка
        pygame.init()
        self.screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        pygame.display.set_caption("Dungeon Crawler Tactical RPG")
        self.clock = pygame.time.Clock()
        self.running = True

        # 2. Инициализация базовых систем и логгера
        self.logger = setup_logger("main_logger", config.LOGS_DIR, "game.log", level=logging.DEBUG)
        self.assets = AssetManager(config.ASSETS_DIR, logger=self.logger)
        self.save_system = SaveSystem(config.SAVES_DIR, logger=self.logger)
        self.card_registry = CardRegistry(os.path.join(config.SRC_DIR, "cards.json"), logger=self.logger)
        self.item_registry = ItemRegistry(os.path.join(config.SRC_DIR, "items.json"), logger=self.logger)

        # 3. Игровые переменные и состояние
        self.state = GameState.LOADING
        self.player: Optional[Player] = None
        self.player_deck: List[Card] = []
        self.inventory_items: List[str] = []
        self.game_map: Optional[GameMap] = None
        self.map_manager: Optional[MapManager] = None
        self.active_enemies: List[BaseEnemy] = []
        self.current_tower_level = 1

        # Ограничение "одна карта за ход" [1]
        self.played_cards_this_turn: List[str] = []

        self.active_combat_enemy: Optional[BaseEnemy] = None
        self.combat_logs: List[str] = []

        # 4. Графический интерфейс
        self.status_bar = StatusBar(x=20, y=20, width=220, height=90)
        self.inventory_panel = InventoryPanel(x=540, y=20, width=240, height=110, rows=2, cols=4)
        self.equipment_panel = EquipmentPanel(x=540, y=140, width=240, height=80)
        self.hand_panel = HandPanel(x=20, y=430, width=760, height=150)

        # Экраны
        self.loading_screen = LoadingScreen(self.screen, self.assets, self.logger)
        self.main_menu = MainMenu(self.screen, self.assets, self.logger)
        self.char_creation_screen = CharCreationScreen(self.screen, self.assets, self.logger)

        # Кнопки
        self.btn_end_combat_turn = Button(630, 360, 150, 40, "ЗАВЕРШИТЬ ХОД")
        self.btn_save_exploration = Button(20, 130, 150, 35, "СОХРАНИТЬ ИГРУ")
        self.btn_return_gameover = Button(300, 380, 200, 50, "В МЕНЮ")

        self.ui_font = pygame.font.SysFont("Arial", 16)
        self.title_font = pygame.font.SysFont("Arial", 48, bold=True)

        if run_loop:
            self._main_loop()

    def transition_to(self, new_state: str) -> None:
        self.logger.info(f"[Состояние] Смена стейта: {self.state.upper()} -> {new_state.upper()}")
        self.state = new_state

    def _create_character(self, name: str, char_class: str) -> None:
        """Создает персонажа выбранного архетипа с набором стартовых вещей [1]."""
        self.logger.info(f"Создание игрового класса {char_class} для персонажа: {name}")

        if char_class == "Warrior":
            stats = PrimaryStats(strength=15, agility=8, intelligence=6, wisdom=11)
            self.player = Player(name, stats, logger=self.logger)
            # Стартовые карты
            self.player_deck = [
                self.card_registry.create_card("strike", level=1),
                self.card_registry.create_card("guard", level=1),
                self.card_registry.create_card("cleave", level=1)
            ]
            # Стартовая экипировка и рюкзак
            self.inventory_items = ["health_potion", "mana_potion"]
            self.player.equip_item(self.item_registry.create_item("iron_sword"))
            self.player.equip_item(self.item_registry.create_item("steel_breastplate"))

        elif char_class == "Mage":
            stats = PrimaryStats(strength=6, agility=9, intelligence=15, wisdom=10)
            self.player = Player(name, stats, logger=self.logger)
            self.player_deck = [
                self.card_registry.create_card("fireball", level=1),
                self.card_registry.create_card("arcane_missiles", level=1),
                self.card_registry.create_card("guard", level=1)
            ]
            self.inventory_items = ["mana_potion", "health_potion"]
            self.player.equip_item(self.item_registry.create_item("wizard_staff"))
            self.player.equip_item(self.item_registry.create_item("mage_robe"))

        else:  # Rogue
            stats = PrimaryStats(strength=9, agility=15, intelligence=10, wisdom=6)
            self.player = Player(name, stats, logger=self.logger)
            self.player_deck = [
                self.card_registry.create_card("poison_sting", level=1),
                self.card_registry.create_card("strike", level=1),
                self.card_registry.create_card("guard", level=1)
            ]
            self.inventory_items = ["health_potion", "mana_potion"]
            self.player.equip_item(self.item_registry.create_item("steel_dagger"))
            self.player.equip_item(self.item_registry.create_item("leather_armor"))

        self.current_tower_level = 1

        # Генерация процедурного первого этажа башни [1]
        self.game_map = GameMap(width=12, height=12, logger=self.logger)
        self.game_map.generate_procedural_floor(num_rooms=3, min_size=3, max_size=4)
        self.map_manager = MapManager(self.game_map, self.player, logger=self.logger)
        self._spawn_map_enemies()

        # Инициация пустого / свежего сохранения при создании [1]
        self.logger.info("Запись начальной конфигурации персонажа в новое сохранение...")
        self.save_system.save_game(self.player, self.player_deck, self.current_tower_level)

        self.transition_to(GameState.EXPLORATION)

    def _spawn_map_enemies(self) -> None:
        self.active_enemies.clear()
        import random
        weapons_pool = ["iron_sword", "steel_dagger", "wizard_staff", "sacred_mace"]
        armors_pool = ["leather_armor", "steel_breastplate", "mage_robe"]

        for pos in self.game_map.enemy_positions:
            if random.random() < 0.4:
                enemy = Orc(x=pos[0], y=pos[1], tower_level=self.current_tower_level, logger=self.logger)
                w = self.item_registry.create_item(random.choice(weapons_pool))
                a = self.item_registry.create_item(random.choice(armors_pool))
                enemy.equip_item(w)
                enemy.equip_item(a)
                self.active_enemies.append(enemy)
            else:
                enemy = Goblin(x=pos[0], y=pos[1], tower_level=self.current_tower_level, logger=self.logger)
                w = self.item_registry.create_item(random.choice(weapons_pool))
                a = self.item_registry.create_item(random.choice(armors_pool))
                enemy.equip_item(w)
                enemy.equip_item(a)
                self.active_enemies.append(enemy)

    def _load_saved_game(self) -> None:
        loaded = self.save_system.load_game(self.card_registry)
        if loaded:
            self.player = loaded["player"]
            self.player.logger = self.logger
            self.player_deck = loaded["deck"]
            for card in self.player_deck:
                card.logger = self.logger
            self.current_tower_level = loaded["tower_level"]
            self.inventory_items = ["health_potion", "iron_sword", "leather_armor"]

            self.game_map = GameMap(width=12, height=12, logger=self.logger)
            self.game_map.generate_procedural_floor(num_rooms=3, min_size=3, max_size=4)
            self.map_manager = MapManager(self.game_map, self.player, logger=self.logger)

            self._spawn_map_enemies()
            self.transition_to(GameState.EXPLORATION)

    def _trigger_combat(self, enemy_pos: Tuple[int, int]) -> None:
        for enemy in self.active_enemies:
            if (enemy.x, enemy.y) == enemy_pos and enemy.is_alive:
                self.active_combat_enemy = enemy
                self.combat_logs = [f"Битва! Враг: {enemy.name} (Ур: {enemy.tower_level})"]
                self.player.ap = self.player.max_ap
                self.player.block = 0
                self.played_cards_this_turn.clear()
                self.hand_panel.update_hand(self.player_deck)
                self.transition_to(GameState.COMBAT)
                return

    def _enemy_combat_turn(self) -> None:
        if not self.active_combat_enemy or not self.active_combat_enemy.is_alive:
            return

        self.logger.info(f"[Бой] Ход противника {self.active_combat_enemy.name}...")
        raw_damage = self.active_combat_enemy.get_attack_damage()
        damage_after_armor = max(1, raw_damage - int(round(self.player.armor)))

        absorbed = 0
        if self.player.block > 0:
            if self.player.block >= damage_after_armor:
                self.player.block -= damage_after_armor
                absorbed = damage_after_armor
                damage_after_armor = 0
            else:
                absorbed = self.player.block
                damage_after_armor -= self.player.block
                self.player.block = 0

        self.player.hp = max(0, self.player.hp - damage_after_armor)
        self.combat_logs.append(f"{self.active_combat_enemy.name} бьет на {damage_after_armor} HP.")
        self.played_cards_this_turn.clear()

        if self.player.hp <= 0:
            self.transition_to(GameState.GAMEOVER)
        else:
            self.player.ap = self.player.max_ap
            self.player.block = 0

    def _main_loop(self) -> None:
        while self.running:
            self._handle_events()
            self._update()
            self._draw()
            self.clock.tick(config.FPS)
        pygame.quit()

    def _handle_events(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                # Автосохранение перед закрытием игры, если сессия запущена [1]
                if self.state in [GameState.EXPLORATION, GameState.COMBAT] and self.player:
                    self.logger.info("Зафиксирован выход из приложения. Выполняется автосохранение прогресса...")
                    self.save_system.save_game(self.player, self.player_deck, self.current_tower_level)
                self.running = False
                return

            if self.state == GameState.LOADING:
                return

            elif self.state == GameState.MENU:
                action = self.main_menu.handle_event(event)
                if action == "new_game":
                    # Перенаправляем игрока на экран создания персонажа вместо прямого старта [1]
                    self.transition_to(GameState.CHARCREATION)
                elif action == "load_game":
                    self._load_saved_game()
                elif action == "exit":
                    self.running = False

            elif self.state == GameState.CHARCREATION:
                action = self.char_creation_screen.handle_event(event)
                if action == "create_char":
                    self._create_character(
                        self.char_creation_screen.char_name,
                        self.char_creation_screen.selected_class
                    )
                elif action == "back_to_menu":
                    self.transition_to(GameState.MENU)

            elif self.state == GameState.EXPLORATION:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.btn_save_exploration.rect.collidepoint(mouse_pos):
                        self.save_system.save_game(self.player, self.player_deck, self.current_tower_level)
                        continue

                    clicked_item_idx = self.inventory_panel.handle_click(mouse_pos, self.inventory_items)
                    if clicked_item_idx is not None:
                        item_id = self.inventory_items[clicked_item_idx]
                        item_obj = self.item_registry.create_item(item_id)

                        if item_obj:
                            if isinstance(item_obj, Consumable):
                                if item_obj.use(self.player):
                                    self.inventory_items.pop(clicked_item_idx)

                            elif isinstance(item_obj, Equipment):
                                old_equipped = getattr(self.player, f"equipped_{item_obj.type}")
                                self.player.equip_item(item_obj)
                                self.inventory_items.pop(clicked_item_idx)
                                if old_equipped:
                                    self.inventory_items.append(old_equipped.id)
                        continue

                    unequip_slot_type = self.equipment_panel.handle_click(mouse_pos)
                    if unequip_slot_type:
                        old_equipped = getattr(self.player, f"equipped_{unequip_slot_type}")
                        if old_equipped:
                            self.player.unequip_item(unequip_slot_type)
                            self.inventory_items.append(old_equipped.id)
                        continue

                # Пошаговое движение
                if event.type == pygame.KEYDOWN:
                    dx, dy = 0, 0
                    if event.key in [pygame.K_LEFT, pygame.K_a]:
                        dx, dy = -1, 0
                    elif event.key in [pygame.K_RIGHT, pygame.K_d]:
                        dx, dy = 1, 0
                    elif event.key in [pygame.K_UP, pygame.K_w]:
                        dx, dy = 0, -1
                    elif event.key in [pygame.K_DOWN, pygame.K_s]:
                        dx, dy = 0, 1

                    if dx != 0 or dy != 0:
                        success, trigger = self.map_manager.move_player(dx, dy)
                        if success:
                            if trigger == "combat_start":
                                self._trigger_combat((self.map_manager.player_x, self.map_manager.player_y))
                            elif trigger and trigger.startswith("loot:"):
                                item_id = trigger.split(":")[1]
                                if len(self.inventory_items) < 8:
                                    self.inventory_items.append(item_id)
                                    self.logger.info(f"Подобран {item_id}.")
                            elif trigger == "stairs_trigger":
                                self.current_tower_level += 1
                                self.game_map.generate_procedural_floor(num_rooms=3, min_size=3, max_size=4)
                                self.map_manager = MapManager(self.game_map, self.player, logger=self.logger)
                                self._spawn_map_enemies()

                        if self.player.ap == 0:
                            ai_logs = self.map_manager.process_enemy_turns(self.active_enemies)
                            for log in ai_logs:
                                self.logger.info(f"[ИИ Врага] {log}")
                            self.player.ap = self.player.max_ap

            elif self.state == GameState.COMBAT:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.btn_end_combat_turn.rect.collidepoint(mouse_pos):
                        self._enemy_combat_turn()
                        continue

                    for widget in self.hand_panel.card_widgets:
                        if widget.rect.collidepoint(mouse_pos):
                            if widget.card.id in self.played_cards_this_turn:
                                self.combat_logs.append("Карта уже была разыграна в этот ход!")
                                continue

                            res = CombatSystem.play_card(widget.card, self.player, self.active_combat_enemy, logger=self.logger)

                            if res.success:
                                self.played_cards_this_turn.append(widget.card.id)
                                self.combat_logs.append(res.message)
                            else:
                                self.combat_logs.append(res.message)

                            self.hand_panel.update_hand(self.player_deck)

                            if not self.active_combat_enemy.is_alive:
                                self.logger.info(f"Противник {self.active_combat_enemy.name} повержен!")
                                dropped_id = self.active_combat_enemy.get_loot_drop()
                                if dropped_id:
                                    if len(self.inventory_items) < 8:
                                        self.inventory_items.append(dropped_id)
                                        self.combat_logs.append(f"Выпал предмет: {dropped_id.replace('_', ' ').title()}")

                                if (self.active_combat_enemy.x, self.active_combat_enemy.y) in self.game_map.enemy_positions:
                                    self.game_map.enemy_positions.remove((self.active_combat_enemy.x, self.active_combat_enemy.y))
                                self.transition_to(GameState.EXPLORATION)
                            break

            elif self.state == GameState.GAMEOVER:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.btn_return_gameover.rect.collidepoint(mouse_pos):
                        self.transition_to(GameState.MENU)

    def _update(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        if self.state == GameState.LOADING:
            success = self.loading_screen.run_loading(config.ASSET_NAMES)
            if success:
                self.transition_to(GameState.MENU)
            else:
                self.running = False
        elif self.state == GameState.MENU:
            self.main_menu.update()
        elif self.state == GameState.CHARCREATION:
            self.char_creation_screen.update()
        elif self.state == GameState.EXPLORATION:
            self.btn_save_exploration.update(mouse_pos)
            self.inventory_panel.update(mouse_pos)
            self.equipment_panel.update(mouse_pos)
        elif self.state == GameState.COMBAT:
            self.btn_end_combat_turn.update(mouse_pos)
            self.hand_panel.update(mouse_pos)
        elif self.state == GameState.GAMEOVER:
            self.btn_return_gameover.update(mouse_pos)

    def _draw(self) -> None:
        self.screen.fill((10, 10, 12))
        if self.state == GameState.LOADING:
            return
        elif self.state == GameState.MENU:
            self.main_menu.draw()
        elif self.state == GameState.CHARCREATION:
            self.char_creation_screen.draw()
        elif self.state == GameState.EXPLORATION:
            self._draw_exploration_grid()
            self.status_bar.draw(self.screen, self.player)
            self.inventory_panel.draw(self.screen, self.inventory_items, self.assets)
            self.equipment_panel.draw(self.screen, self.player, self.assets)
            self.btn_save_exploration.draw(self.screen)
            tower_surf = self.ui_font.render(f"Этаж башни: {self.current_tower_level}", True, (255, 215, 0))
            self.screen.blit(tower_surf, (20, 180))
        elif self.state == GameState.COMBAT:
            self._draw_combat_arena()
            self.status_bar.draw(self.screen, self.player)
            self.hand_panel.draw(self.screen, self.player, self.assets)
            self.btn_end_combat_turn.draw(self.screen)
        elif self.state == GameState.GAMEOVER:
            self.screen.fill((20, 5, 5))
            gameover_surf = self.title_font.render("ВЫ ПОГИБЛИ", True, (255, 50, 50))
            self.screen.blit(gameover_surf, (config.SCREEN_WIDTH // 2 - gameover_surf.get_width() // 2, 200))
            self.btn_return_gameover.draw(self.screen)
        pygame.display.flip()

    def _draw_exploration_grid(self) -> None:
        cell_size = 24
        start_x, start_y = 245, 130
        floor_img = self.assets.get_image("floor.png", (cell_size, cell_size))
        wall_img = self.assets.get_image("wall.png", (cell_size, cell_size))

        for y in range(self.game_map.height):
            for x in range(self.game_map.width):
                pos_x = start_x + x * cell_size
                pos_y = start_y + y * cell_size
                if self.game_map.grid[y][x]:
                    self.screen.blit(floor_img, (pos_x, pos_y))
                else:
                    self.screen.blit(wall_img, (pos_x, pos_y))

        if self.game_map.stairs_down:
            sx, sy = self.game_map.stairs_down
            pygame.draw.circle(self.screen, (218, 165, 32), (start_x + sx * cell_size + 12, start_y + sy * cell_size + 12), 8)
            pygame.draw.circle(self.screen, (255, 255, 255), (start_x + sx * cell_size + 12, start_y + sy * cell_size + 12), 8, 1)

        for lx, ly in self.game_map.loot.keys():
            pygame.draw.rect(self.screen, (139, 69, 19), (start_x + lx * cell_size + 4, start_y + ly * cell_size + 4, 16, 16))
            pygame.draw.rect(self.screen, (255, 215, 0), (start_x + lx * cell_size + 4, start_y + ly * cell_size + 4, 16, 16), 1)

        for enemy in self.active_enemies:
            if enemy.is_alive:
                color = (220, 40, 40) if isinstance(enemy, Orc) else (200, 140, 50)
                pygame.draw.rect(self.screen, color, (start_x + enemy.x * cell_size + 4, start_y + enemy.y * cell_size + 4, 16, 16))
                pygame.draw.circle(self.screen, (0, 0, 0), (start_x + enemy.x * cell_size + 12, start_y + enemy.y * cell_size + 12), 3)

        px, py = self.map_manager.player_x, self.map_manager.player_y
        pygame.draw.circle(self.screen, (50, 150, 255), (start_x + px * cell_size + 12, start_y + py * cell_size + 12), 8)
        pygame.draw.circle(self.screen, (255, 255, 255), (start_x + px * cell_size + 12, start_y + py * cell_size + 12), 8, 2)

    def _draw_combat_arena(self) -> None:
        pygame.draw.circle(self.screen, (50, 150, 255), (150, 260), 40)
        pygame.draw.circle(self.screen, (255, 255, 255), (150, 260), 40, 2)
        player_lbl = self.ui_font.render(self.player.name, True, (255, 255, 255))
        self.screen.blit(player_lbl, (150 - player_lbl.get_width() // 2, 310))

        if self.player.block > 0:
            block_lbl = self.ui_font.render(f"[Блок: {self.player.block}]", True, (100, 200, 255))
            self.screen.blit(block_lbl, (150 - block_lbl.get_width() // 2, 210))

        if self.active_combat_enemy:
            pygame.draw.circle(self.screen, (220, 50, 50), (650, 260), 40)
            pygame.draw.circle(self.screen, (255, 255, 255), (650, 260), 40, 2)
            enemy_lbl = self.ui_font.render(f"{self.active_combat_enemy.name} ({self.active_combat_enemy.hp}/{self.active_combat_enemy.max_hp} HP)", True, (255, 255, 255))
            self.screen.blit(enemy_lbl, (650 - enemy_lbl.get_width() // 2, 310))

        log_y = 350
        for log in self.combat_logs[-4:]:
            log_surf = self.ui_font.render(log, True, (200, 180, 100))
            self.screen.blit(log_surf, (20, log_y))
            log_y += 18


if __name__ == "__main__":
    GameApp()
