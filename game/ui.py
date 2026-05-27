# ROOT/game/ui.py
import pygame
import logging
from typing import List, Tuple, Optional, Any
from game.assets import AssetManager

class UIElement:
    """Абстрактный базовый класс для всех компонентов интерфейса [1]."""
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        self.is_hovered = False

    def update(self, mouse_pos: Tuple[int, int]) -> None:
        """Обновляет состояние наведения курсора мыши на элемент [1]."""
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовывает компонент на переданной поверхности."""
        pass


class StatusBar(UIElement):
    """Компонент отображения текущих числовых ресурсов игрока (HP, MP) и очков действия (AP) [1]."""
    def __init__(self, x: int, y: int, width: int, height: int):
        super().__init__(x, y, width, height)
        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 14)

    def draw(self, surface: pygame.Surface, player) -> None:
        pygame.draw.rect(surface, (30, 30, 35), self.rect)
        pygame.draw.rect(surface, (100, 100, 110), self.rect, 1)

        # 1. Бар Здоровья (Красный)
        hp_pct = max(0.0, min(1.0, player.hp / player.max_hp)) if player.max_hp > 0 else 0.0
        max_bar_w = self.rect.width - 24
        pygame.draw.rect(surface, (120, 20, 20), (self.rect.x + 12, self.rect.y + 12, max_bar_w, 16))
        pygame.draw.rect(surface, (230, 40, 40), (self.rect.x + 12, self.rect.y + 12, int(max_bar_w * hp_pct), 16))

        hp_text = self.font.render(f"HP: {player.hp}/{player.max_hp}", True, (255, 255, 255))
        surface.blit(hp_text, (self.rect.x + 20, self.rect.y + 13))

        # 2. Бар Маны (Синий)
        mp_pct = max(0.0, min(1.0, player.mp / player.max_mp)) if player.max_mp > 0 else 0.0
        pygame.draw.rect(surface, (20, 20, 120), (self.rect.x + 12, self.rect.y + 36, max_bar_w, 16))
        pygame.draw.rect(surface, (40, 120, 230), (self.rect.x + 12, self.rect.y + 36, int(max_bar_w * mp_pct), 16))

        mp_text = self.font.render(f"MP: {player.mp}/{player.max_mp}", True, (255, 255, 255))
        surface.blit(mp_text, (self.rect.x + 20, self.rect.y + 37))

        # 3. Индикаторы очков действия AP (Золотые круги) [1]
        ap_start_x = self.rect.x + 12
        ap_y = self.rect.y + 60
        for i in range(player.max_ap):
            color = (255, 215, 0) if i < player.ap else (80, 80, 80)
            pygame.draw.circle(surface, color, (ap_start_x + i * 18 + 8, ap_y + 8), 6)
            pygame.draw.circle(surface, (200, 200, 200), (ap_start_x + i * 18 + 8, ap_y + 8), 6, 1)


class CardWidget(UIElement):
    """Виджет отображения отдельной карты на экране. Реализует Hover-эффект приподнятия [1]."""
    def __init__(self, x: int, y: int, width: int, height: int, card):
        super().__init__(x, y, width, height)
        self.card = card
        pygame.font.init()
        self.title_font = pygame.font.SysFont("Arial", 12, bold=True)
        self.desc_font = pygame.font.SysFont("Arial", 10)

    def draw(self, surface: pygame.Surface, player, asset_manager: Optional[AssetManager] = None) -> None:
        bg_color = (55, 55, 75) if self.is_hovered else (40, 40, 45)
        border_color = (255, 215, 0) if self.is_hovered else (140, 140, 140)

        draw_rect = self.rect.copy()
        if self.is_hovered:
            draw_rect.y -= 6

        pygame.draw.rect(surface, bg_color, draw_rect)
        pygame.draw.rect(surface, border_color, draw_rect, 2)

        title_surf = self.title_font.render(self.card.name, True, (255, 255, 255))
        surface.blit(title_surf, (draw_rect.x + 8, draw_rect.y + 8))

        cost_str = f"AP: {self.card.cost_ap} | MP: {self.card.cost_mp}"
        cost_surf = self.desc_font.render(cost_str, True, (200, 200, 200))
        surface.blit(cost_surf, (draw_rect.x + 8, draw_rect.y + 24))

        effective_val = self.card.get_effective_value(player.stats)
        val_str = f"Сила: {int(round(effective_val))}"
        val_color = (120, 255, 120) if self.card.type == "Attack" else (120, 200, 255)
        val_surf = self.desc_font.render(val_str, True, val_color)
        surface.blit(val_surf, (draw_rect.x + 8, draw_rect.y + 40))

        lvl_str = f"Ур: {self.card.level}"
        lvl_surf = self.desc_font.render(lvl_str, True, (255, 165, 0))
        surface.blit(lvl_surf, (draw_rect.x + 8, draw_rect.height - 20 + draw_rect.y))

        if asset_manager:
            icon_surf = asset_manager.get_image(f"{self.card.id}.png", size=(28, 28))
            surface.blit(icon_surf, (draw_rect.x + draw_rect.width - 36, draw_rect.y + 8))


class HandPanel(UIElement):
    """Панель управления картами в руке. Центрирует их по горизонтали."""
    def __init__(self, x: int, y: int, width: int, height: int):
        super().__init__(x, y, width, height)
        self.card_widgets: List[CardWidget] = []

    def update_hand(self, cards: list) -> None:
        self.card_widgets.clear()
        if not cards:
            return

        card_w, card_h = 105, 135
        gap = 12
        total_w = len(cards) * card_w + (len(cards) - 1) * gap

        start_x = self.rect.x + (self.rect.width - total_w) // 2
        start_y = self.rect.y + (self.rect.height - card_h) // 2

        for i, card in enumerate(cards):
            cx = start_x + i * (card_w + gap)
            self.card_widgets.append(CardWidget(cx, start_y, card_w, card_h, card))

    def update(self, mouse_pos: Tuple[int, int]) -> None:
        super().update(mouse_pos)
        for widget in self.card_widgets:
            widget.update(mouse_pos)

    def draw(self, surface: pygame.Surface, player, asset_manager: Optional[AssetManager] = None) -> None:
        pygame.draw.rect(surface, (15, 15, 20), self.rect)
        pygame.draw.rect(surface, (50, 50, 60), self.rect, 1)

        for widget in self.card_widgets:
            widget.draw(surface, player, asset_manager)


class InventoryPanel(UIElement):
    """
    Панель ячеек сумки (инвентаря) [1].
    Поддерживает клики мыши по ячейкам для применения предметов [1].
    """
    def __init__(self, x: int, y: int, width: int, height: int, rows: int = 2, cols: int = 4):
        super().__init__(x, y, width, height)
        self.rows = rows
        self.cols = cols
        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 11)

    def handle_click(self, mouse_pos: Tuple[int, int], items: List[str]) -> Optional[int]:
        """
        Проверяет, по какой ячейке инвентаря был совершен клик.
        Возвращает индекс кликнутого предмета в списке или None, если промахнулись [1].
        """
        cell_size = 44
        gap = 8
        start_x = self.rect.x + 12
        start_y = self.rect.y + 12

        for r in range(self.rows):
            for c in range(self.cols):
                idx = r * self.cols + c
                cell_x = start_x + c * (cell_size + gap)
                cell_y = start_y + r * (cell_size + gap)
                cell_rect = pygame.Rect(cell_x, cell_y, cell_size, cell_size)

                if cell_rect.collidepoint(mouse_pos) and idx < len(items):
                    return idx
        return None

    def draw(self, surface: pygame.Surface, items: List[str], asset_manager: Optional[AssetManager] = None) -> None:
        pygame.draw.rect(surface, (25, 25, 30), self.rect)
        pygame.draw.rect(surface, (70, 70, 80), self.rect, 1)

        cell_size = 44
        gap = 8
        start_x = self.rect.x + 12
        start_y = self.rect.y + 12
        mouse_pos = pygame.mouse.get_pos()
        hovered_item: Optional[str] = None

        for r in range(self.rows):
            for c in range(self.cols):
                idx = r * self.cols + c
                cell_x = start_x + c * (cell_size + gap)
                cell_y = start_y + r * (cell_size + gap)
                cell_rect = pygame.Rect(cell_x, cell_y, cell_size, cell_size)

                is_cell_hovered = cell_rect.collidepoint(mouse_pos)
                bg_color = (48, 48, 55) if is_cell_hovered else (32, 32, 36)
                pygame.draw.rect(surface, bg_color, cell_rect)
                pygame.draw.rect(surface, (110, 110, 120), cell_rect, 1)

                if idx < len(items):
                    item_name = items[idx]
                    if asset_manager:
                        icon = asset_manager.get_image(f"{item_name}.png", size=(cell_size - 8, cell_size - 8))
                        surface.blit(icon, (cell_x + 4, cell_y + 4))

                    if is_cell_hovered:
                        hovered_item = item_name

        if hovered_item:
            self._draw_tooltip(surface, hovered_item, mouse_pos)

    def _draw_tooltip(self, surface: pygame.Surface, item_name: str, mouse_pos: Tuple[int, int]) -> None:
        clean_name = item_name.replace("_", " ").title()
        text_surf = self.font.render(clean_name, True, (255, 255, 255))

        tw, th = text_surf.get_width() + 16, text_surf.get_height() + 12
        tx, ty = mouse_pos[0] + 16, mouse_pos[1] + 16

        if tx + tw > surface.get_width():
            tx = mouse_pos[0] - tw - 12

        tooltip_rect = pygame.Rect(tx, ty, tw, th)
        pygame.draw.rect(surface, (12, 12, 15), tooltip_rect)
        pygame.draw.rect(surface, (210, 180, 100), tooltip_rect, 1)
        surface.blit(text_surf, (tx + 8, ty + 6))


class EquipmentPanel(UIElement):
    """
    Панель отображения надетой экипировки [1].
    Содержит интерактивные слоты для Оружия и Доспеха [1].
    """
    def __init__(self, x: int, y: int, width: int, height: int):
        super().__init__(x, y, width, height)
        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 11)

        self.slot_size = 44
        # Интерактивные зоны слотов внутри панели
        self.weapon_rect = pygame.Rect(self.rect.x + 15, self.rect.y + 25, self.slot_size, self.slot_size)
        self.armor_rect = pygame.Rect(self.rect.x + 75, self.rect.y + 25, self.slot_size, self.slot_size)

    def handle_click(self, mouse_pos: Tuple[int, int]) -> Optional[str]:
        """
        Проверяет клик по слотам экипировки.
        Возвращает 'weapon' или 'armor' для снятия вещи, или None [1].
        """
        if self.weapon_rect.collidepoint(mouse_pos):
            return "weapon"
        elif self.armor_rect.collidepoint(mouse_pos):
            return "armor"
        return None

    def draw(self, surface: pygame.Surface, player, asset_manager: Optional[AssetManager] = None) -> None:
        # Фон панели экипировки
        pygame.draw.rect(surface, (25, 25, 30), self.rect)
        pygame.draw.rect(surface, (70, 70, 80), self.rect, 1)

        # Текстовая шапка
        title_lbl = self.font.render("ЭКИПИРОВКА", True, (200, 200, 200))
        surface.blit(title_lbl, (self.rect.x + 15, self.rect.y + 6))

        mouse_pos = pygame.mouse.get_pos()

        # 1. Слот Оружия
        w_hover = self.weapon_rect.collidepoint(mouse_pos)
        w_bg = (48, 48, 55) if w_hover else (32, 32, 36)
        pygame.draw.rect(surface, w_bg, self.weapon_rect)
        pygame.draw.rect(surface, (200, 180, 100) if player.equipped_weapon else (80, 80, 80), self.weapon_rect, 1)

        if player.equipped_weapon:
            if asset_manager:
                icon = asset_manager.get_image(f"{player.equipped_weapon.id}.png", size=(self.slot_size - 8, self.slot_size - 8))
                surface.blit(icon, (self.weapon_rect.x + 4, self.weapon_rect.y + 4))
            if w_hover:
                self._draw_tooltip(surface, player.equipped_weapon.name, player.equipped_weapon.description, mouse_pos)
        else:
            lbl = self.font.render("Оружие", True, (80, 80, 80))
            surface.blit(lbl, (self.weapon_rect.x + (self.slot_size - lbl.get_width()) // 2, self.weapon_rect.y + 16))

        # 2. Слот Доспеха
        a_hover = self.armor_rect.collidepoint(mouse_pos)
        a_bg = (48, 48, 55) if a_hover else (32, 32, 36)
        pygame.draw.rect(surface, a_bg, self.armor_rect)
        pygame.draw.rect(surface, (200, 180, 100) if player.equipped_armor else (80, 80, 80), self.armor_rect, 1)

        if player.equipped_armor:
            if asset_manager:
                icon = asset_manager.get_image(f"{player.equipped_armor.id}.png", size=(self.slot_size - 8, self.slot_size - 8))
                surface.blit(icon, (self.armor_rect.x + 4, self.armor_rect.y + 4))
            if a_hover:
                self._draw_tooltip(surface, player.equipped_armor.name, player.equipped_armor.description, mouse_pos)
        else:
            lbl = self.font.render("Доспех", True, (80, 80, 80))
            surface.blit(lbl, (self.armor_rect.x + (self.slot_size - lbl.get_width()) // 2, self.armor_rect.y + 16))

    def _draw_tooltip(self, surface: pygame.Surface, name: str, desc: str, mouse_pos: Tuple[int, int]) -> None:
        """Отрисовывает плавающее окно подсказки с характеристиками вещи [1]."""
        text_name = self.font.render(name, True, (255, 215, 0))
        text_desc = self.font.render(desc, True, (200, 200, 200))

        tw = max(text_name.get_width(), text_desc.get_width()) + 16
        th = text_name.get_height() + text_desc.get_height() + 14
        tx, ty = mouse_pos[0] + 16, mouse_pos[1] + 16

        if tx + tw > surface.get_width():
            tx = mouse_pos[0] - tw - 12

        tooltip_rect = pygame.Rect(tx, ty, tw, th)
        pygame.draw.rect(surface, (12, 12, 15), tooltip_rect)
        pygame.draw.rect(surface, (210, 180, 100), tooltip_rect, 1)

        surface.blit(text_name, (tx + 8, ty + 6))
        surface.blit(text_desc, (tx + 8, ty + 6 + text_name.get_height() + 4))
