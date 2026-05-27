# ROOT/src/combat.py
import random
import logging
from dataclasses import dataclass
from typing import Protocol, runtime_checkable, Optional

@dataclass
class CombatResult:
    """Данные о результатах применения карты (SOLID: Data Transfer Object)."""
    success: bool
    message: str
    damage_dealt: int = 0
    block_gained: int = 0
    is_critical: bool = False
    cost_ap: int = 0
    cost_mp: int = 0


@runtime_checkable
class Combatant(Protocol):
    """
    Протокол, описывающий требования к участникам боя (SOLID: Interface Segregation).
    """
    name: str
    hp: int
    max_hp: int
    ap: int
    mp: int
    armor: float
    crit_chance: float
    crit_damage_multiplier: float
    block: int
    stats: any
    logger: logging.Logger  # Добавлено наличие логгера в протокол участников


class CombatSystem:
    """
    Класс управления расчётом боя.
    Отвечает за проверку и списание ресурсов, применение эффектов карт и учёт брони/блока.
    Интегрирован с системой логирования [1].
    """
    @staticmethod
    def play_card(card, source: Combatant, target: Combatant, logger: Optional[logging.Logger] = None) -> CombatResult:
        """
        Применяет карту от источника (source) к цели (target).
        Внедряет логгер явно или переиспользует логгер источника [1].
        """
        # Динамический выбор логгера для изоляции и слабой связности
        active_logger = logger or getattr(source, "logger", None) or logging.getLogger("null_logger")

        if not hasattr(source, 'block'):
            source.block = 0
        if not hasattr(target, 'block'):
            target.block = 0

        active_logger.info(f"{source.name} пытается разыграть карту '{card.name}' на {target.name}")

        # 1. Проверка доступности ресурсов (ОД и ОМ)
        if source.ap < card.cost_ap:
            err_msg = f"Недостаточно ОД у {source.name}. Требуется: {card.cost_ap}, доступно: {source.ap}"
            active_logger.warning(err_msg)
            return CombatResult(success=False, message=err_msg)

        if source.mp < card.cost_mp:
            err_msg = f"Недостаточно ОМ у {source.name}. Требуется: {card.cost_mp}, доступно: {source.mp}"
            active_logger.warning(err_msg)
            return CombatResult(success=False, message=err_msg)

        # 2. Списание ресурсов
        source.ap -= card.cost_ap
        source.mp -= card.cost_mp
        active_logger.debug(
            f"{source.name} расходует ресурсы: {card.cost_ap} ОД, {card.cost_mp} ОМ. "
            f"Текущий запас: ОД={source.ap}, ОМ={source.mp}"
        )

        # 3. Расчёт базового значения карты со скейлингом характеристик источника
        effective_value = card.get_effective_value(source.stats)
        final_value = int(round(effective_value))
        active_logger.debug(f"Рассчитано базовое значение карты '{card.name}' (со скейлингом): {effective_value:.2f}")

        # 4. Обработка эффектов карты по типам
        if card.type == "Attack":
            # Расчёт критического удара применяется исключительно к атакующим картам
            is_crit = False
            crit_chance = getattr(source, "crit_chance", 0.0)
            if random.random() < crit_chance:
                is_crit = True
                crit_multiplier = getattr(source, "crit_damage_multiplier", 1.5)
                effective_value *= crit_multiplier
                final_value = int(round(effective_value))
                active_logger.info(
                    f"КРИТИЧЕСКИЙ УДАР! Множитель {crit_multiplier:.2f}x увеличил урон до {final_value}"
                )

            # Урон уменьшается на показатель брони цели
            target_armor = getattr(target, "armor", 0.0)
            damage_after_armor = max(1, final_value - int(round(target_armor)))
            active_logger.debug(
                f"Урон по '{target.name}' до брони: {final_value}, "
                f"броня цели: {target_armor:.1f}, урон после брони: {damage_after_armor}"
            )

            # Урон поглощается блоком цели
            damage_dealt = damage_after_armor
            absorbed_block = 0
            if target.block > 0:
                if target.block >= damage_after_armor:
                    target.block -= damage_after_armor
                    absorbed_block = damage_after_armor
                    damage_dealt = 0
                else:
                    absorbed_block = target.block
                    damage_dealt -= target.block
                    target.block = 0
                active_logger.debug(
                    f"Блок цели '{target.name}' поглотил {absorbed_block} урона. "
                    f"Остаток блока цели: {target.block}"
                )

            # Снятие оставшегося урона из HP цели
            old_hp = target.hp
            target.hp = max(0, target.hp - damage_dealt)
            active_logger.info(f"{target.name} получает урон по здоровью: {old_hp} HP -> {target.hp} HP")

            crit_suffix = " КРИТ!" if is_crit else ""
            msg = (f"{source.name} применяет '{card.name}' на {target.name}{crit_suffix}. "
                   f"Урон после брони: {damage_after_armor}. Поглощено блоком: {absorbed_block}. "
                   f"Нанесено урона по HP: {damage_dealt}.")

            return CombatResult(
                success=True,
                message=msg,
                damage_dealt=damage_dealt,
                is_critical=is_crit,
                cost_ap=card.cost_ap,
                cost_mp=card.cost_mp
            )

        elif card.type == "Defense":
            # Защитная карта добавляет блок
            source.block += final_value
            msg = f"{source.name} применяет '{card.name}' и получает {final_value} единиц блока."
            active_logger.info(
                f"{source.name} увеличил показатель блокирования: "
                f"{source.block - final_value} -> {source.block}"
            )
            return CombatResult(
                success=True,
                message=msg,
                block_gained=final_value,
                is_critical=False,
                cost_ap=card.cost_ap,
                cost_mp=card.cost_mp
            )

        elif card.type in ["Buff", "Debuff"]:
            msg = f"{source.name} разыгрывает карту поддержки '{card.name}'."
            active_logger.info(msg)
            return CombatResult(
                success=True,
                message=msg,
                cost_ap=card.cost_ap,
                cost_mp=card.cost_mp
            )

        err_msg = f"Попытка разыграть карту неизвестного типа: {card.type}"
        active_logger.error(err_msg)
        return CombatResult(success=False, message=err_msg)
