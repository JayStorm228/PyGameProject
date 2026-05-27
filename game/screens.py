# ROOT/game/screens.py
import pygame
import logging
from typing import Tuple, Optional, Dict, List
from game.assets import AssetManager

class Button:
    def __init__(self, x: int, y: int, width: int, height: int, text: str):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.is_hovered = False
        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 16, bold=True)

    def update(self, mouse_pos: Tuple[int, int]) -> None:
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface: pygame.Surface) -> None:
        bg_color = (60, 60, 70) if self.is_hovered else (40, 40, 45)
        border_color = (255, 215, 0) if self.is_hovered else (100, 100, 110)
        pygame.draw.rect(surface, bg_color, self.rect)
        pygame.draw.rect(surface, border_color, self.rect, 2)

        text_surf = self.font.render(self.text, True, (255, 255, 255))
        text_x = self.rect.x + (self.rect.width - text_surf.get_width()) // 2
        text_y = self.rect.y + (self.rect.height - text_surf.get_height()) // 2
        surface.blit(text_surf, (text_x, text_y))


class LoadingScreen:
    def __init__(self, screen: pygame.Surface, asset_manager: AssetManager, logger: Optional[logging.Logger] = None):
        self.screen = screen
        self.asset_manager = asset_manager
        self.logger = logger or logging.getLogger("null_logger")
        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 16)
        self.title_font = pygame.font.SysFont("Arial", 28, bold=True)

    def run_loading(self, asset_names: list) -> bool:
        self.logger.info("Процедурная генерация ассетов в ОЗУ...")
        total = len(asset_names)

        for idx, filename in enumerate(asset_names):
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return False

            size = (64, 64)
            if "menu_bg" in filename:
                size = (self.screen.get_width(), self.screen.get_height())
            elif filename in ["floor.png", "wall.png"]:
                size = (24, 24)

            self.asset_manager.get_image(filename, size=size)

            self.screen.fill((15, 15, 18))
            sw, sh = self.screen.get_width(), self.screen.get_height()

            title_surf = self.title_font.render("ГЕНЕРАЦИЯ АССЕТОВ...", True, (255, 255, 255))
            self.screen.blit(title_surf, (sw // 2 - title_surf.get_width() // 2, sh // 2 - 80))

            status_text = f"Генерация: {filename} ({idx + 1}/{total})"
            status_surf = self.font.render(status_text, True, (180, 180, 180))
            self.screen.blit(status_surf, (sw // 2 - status_surf.get_width() // 2, sh // 2 - 20))

            bar_w, bar_h = 400, 20
            bar_x = sw // 2 - bar_w // 2
            bar_y = sh // 2 + 15
            pygame.draw.rect(self.screen, (60, 60, 70), (bar_x, bar_y, bar_w, bar_h), 2)

            progress_pct = (idx + 1) / total
            fill_w = int((bar_w - 6) * progress_pct)
            if fill_w > 0:
                pygame.draw.rect(self.screen, (200, 180, 100), (bar_x + 3, bar_y + 3, fill_w, bar_h - 6))

            pygame.display.flip()
            pygame.time.delay(15)

        return True


class MainMenu:
    def __init__(self, screen: pygame.Surface, asset_manager: AssetManager, logger: Optional[logging.Logger] = None):
        self.screen = screen
        self.asset_manager = asset_manager
        self.logger = logger or logging.getLogger("null_logger")
        pygame.font.init()
        self.title_font = pygame.font.SysFont("Arial", 42, bold=True)

        sw, sh = screen.get_width(), screen.get_height()
        btn_w, btn_h = 220, 45
        start_y = sh // 2 - 30

        self.btn_new = Button((sw - btn_w) // 2, start_y, btn_w, btn_h, "НОВАЯ ИГРА")
        self.btn_load = Button((sw - btn_w) // 2, start_y + 60, btn_w, btn_h, "ЗАГРУЗИТЬ ИГРУ")
        self.btn_exit = Button((sw - btn_w) // 2, start_y + 120, btn_w, btn_h, "ВЫХОД")
        self.buttons = [self.btn_new, self.btn_load, self.btn_exit]

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = pygame.mouse.get_pos()
            if self.btn_new.rect.collidepoint(mouse_pos):
                return "new_game"
            elif self.btn_load.rect.collidepoint(mouse_pos):
                return "load_game"
            elif self.btn_exit.rect.collidepoint(mouse_pos):
                return "exit"
        return None

    def update(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        for btn in self.buttons:
            btn.update(mouse_pos)

    def draw(self) -> None:
        sw, sh = self.screen.get_width(), self.screen.get_height()
        bg_image = self.asset_manager.get_image("menu_bg.png", size=(sw, sh))
        self.screen.blit(bg_image, (0, 0))

        title_surf = self.title_font.render("DUNGEON CRAWLER RPG", True, (255, 215, 0))
        self.screen.blit(title_surf, (sw // 2 - title_surf.get_width() // 2, sh // 2 - 140))

        for btn in self.buttons:
            btn.draw(self.screen)


class CharCreationScreen:
    """
    Экран создания игрового персонажа.
    Обрабатывает ввод имени и выбор игрового архетипа [1].
    """
    def __init__(self, screen: pygame.Surface, asset_manager: AssetManager, logger: Optional[logging.Logger] = None):
        self.screen = screen
        self.asset_manager = asset_manager
        self.logger = logger or logging.getLogger("null_logger")

        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 16)
        self.font_bold = pygame.font.SysFont("Arial", 16, bold=True)
        self.title_font = pygame.font.SysFont("Arial", 32, bold=True)

        self.char_name = "Player"
        self.selected_class = "Warrior"  # Класс по умолчанию

        sw, sh = screen.get_width(), screen.get_height()

        # Переключатели классов героля
        self.btn_warrior = Button(sw // 2 - 210, 210, 130, 36, "ВОИН")
        self.btn_mage = Button(sw // 2 - 65, 210, 130, 36, "МАГ")
        self.btn_rogue = Button(sw // 2 + 80, 210, 130, 36, "РАЗБОЙНИК")

        # Финальные кнопки подтверждения/возврата
        self.btn_create = Button(sw // 2 - 100, 420, 200, 42, "СОЗДАТЬ ГЕРОЯ")
        self.btn_back = Button(sw // 2 - 100, 475, 200, 42, "НАЗАД")

        # Интерактивное поле ввода текста
        self.input_rect = pygame.Rect(sw // 2 - 150, 130, 300, 36)
        self.input_active = False

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        mouse_pos = pygame.mouse.get_pos()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Активация/деактивация инпута имени
            self.input_active = self.input_rect.collidepoint(mouse_pos)

            # Переключение архетипов
            if self.btn_warrior.rect.collidepoint(mouse_pos):
                self.selected_class = "Warrior"
            elif self.btn_mage.rect.collidepoint(mouse_pos):
                self.selected_class = "Mage"
            elif self.btn_rogue.rect.collidepoint(mouse_pos):
                self.selected_class = "Rogue"

            # Клики по функциональным кнопкам
            if self.btn_create.rect.collidepoint(mouse_pos):
                if len(self.char_name.strip()) > 0:
                    return "create_char"
            elif self.btn_back.rect.collidepoint(mouse_pos):
                return "back_to_menu"

        # Набор букв с клавиатуры при фокусе в поле ввода [1]
        elif event.type == pygame.KEYDOWN and self.input_active:
            if event.key == pygame.K_BACKSPACE:
                self.char_name = self.char_name[:-1]
            elif event.key in [pygame.K_RETURN, pygame.K_ESCAPE]:
                self.input_active = False
            else:
                # Ограничиваем имя 12 символами
                if len(self.char_name) < 12 and event.unicode.isprintable():
                    self.char_name += event.unicode
        return None

    def update(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        self.btn_warrior.update(mouse_pos)
        self.btn_mage.update(mouse_pos)
        self.btn_rogue.update(mouse_pos)
        self.btn_create.update(mouse_pos)
        self.btn_back.update(mouse_pos)

        # Подсвечиваем активный класс
        self.btn_warrior.is_hovered = (self.selected_class == "Warrior") or self.btn_warrior.rect.collidepoint(mouse_pos)
        self.btn_mage.is_hovered = (self.selected_class == "Mage") or self.btn_mage.rect.collidepoint(mouse_pos)
        self.btn_rogue.is_hovered = (self.selected_class == "Rogue") or self.btn_rogue.rect.collidepoint(mouse_pos)

    def draw(self) -> None:
        sw, sh = self.screen.get_width(), self.screen.get_height()
        bg_image = self.asset_manager.get_image("menu_bg.png", size=(sw, sh))
        self.screen.blit(bg_image, (0, 0))

        # Заголовок
        title_surf = self.title_font.render("СОЗДАНИЕ ПЕРСОНАЖА", True, (255, 215, 0))
        self.screen.blit(title_surf, (sw // 2 - title_surf.get_width() // 2, 45))

        # Текст над вводом
        name_lbl = self.font.render("Введите имя искателя приключений:", True, (200, 200, 200))
        self.screen.blit(name_lbl, (sw // 2 - name_lbl.get_width() // 2, 105))

        # Поле ввода
        box_color = (60, 60, 70) if self.input_active else (35, 35, 40)
        border_color = (255, 215, 0) if self.input_active else (100, 100, 110)
        pygame.draw.rect(self.screen, box_color, self.input_rect)
        pygame.draw.rect(self.screen, border_color, self.input_rect, 2)

        # Имя
        text_surf = self.font.render(self.char_name, True, (255, 255, 255))
        self.screen.blit(text_surf, (self.input_rect.x + 10, self.input_rect.y + (self.input_rect.height - text_surf.get_height()) // 2))

        # Текст выбора класса
        class_lbl = self.font.render("Выберите архетип героя:", True, (200, 200, 200))
        self.screen.blit(class_lbl, (sw // 2 - class_lbl.get_width() // 2, 185))

        self.btn_warrior.draw(self.screen)
        self.btn_mage.draw(self.screen)
        self.btn_rogue.draw(self.screen)

        # Информационная плашка с характеристиками выбранного архетипа
        self._draw_stats_preview()

        self.btn_create.draw(self.screen)
        self.btn_back.draw(self.screen)

    def _draw_stats_preview(self) -> None:
        """Отрисовывает плашку со статами и набором стартовых вещей [1]."""
        sw, sh = self.screen.get_width(), self.screen.get_height()
        box = pygame.Rect(sw // 2 - 210, 265, 420, 130)
        pygame.draw.rect(self.screen, (20, 20, 25), box)
        pygame.draw.rect(self.screen, (70, 70, 80), box, 1)

        if self.selected_class == "Warrior":
            lines = [
                "Архетип: ВОИН (Живучесть, плотная броня и ближний бой)",
                "Характеристики: Str: 15, Agi: 8, Int: 6, Wis: 11",
                "Стартовое снаряжение: Iron Sword, Steel Breastplate",
                "Стартовая колода: Strike, Guard, Cleave"
            ]
        elif self.selected_class == "Mage":
            lines = [
                "Архетип: МАГ (Волшебные стрелы, огненные сферы и упор на ману)",
                "Характеристики: Str: 6, Agi: 9, Int: 15, Wis: 10",
                "Стартовое снаряжение: Wizard Staff, Mage Robe",
                "Стартовая колода: Fireball, Arcane Missiles, Guard"
            ]
        else:
            lines = [
                "Архетип: РАЗБОЙНИК (Быстрый темп, уклонения и яд)",
                "Характеристики: Str: 9, Agi: 15, Int: 10, Wis: 6",
                "Стартовое снаряжение: Steel Dagger, Leather Armor",
                "Стартовая колода: Poison Sting, Strike, Guard"
            ]

        y_offset = box.y + 12
        for line in lines:
            color = (255, 215, 0) if "Архетип:" in line else (180, 180, 180)
            line_surf = self.font.render(line, True, color)
            self.screen.blit(line_surf, (box.x + 15, y_offset))
            y_offset += 26
