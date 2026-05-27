# ROOT/src/player.py
import logging
from typing import Optional, List, Any
from src.items import Equipment, Item

class PrimaryStats:
    def __init__(self, strength: int = 10, agility: int = 10, intelligence: int = 10, wisdom: int = 10):
        self.strength = strength
        self.agility = agility
        self.intelligence = intelligence
        self.wisdom = wisdom


class Player:
    def __init__(self, name: str, stats: PrimaryStats, logger: Optional[logging.Logger] = None):
        self.name = name
        self._stats = stats
        self.logger = logger or logging.getLogger("null_logger")

        self.inventory: List[Item] = []
        self.equipped_weapon: Optional[Equipment] = None
        self.equipped_armor: Optional[Equipment] = None

        self.max_hp = 0
        self.hp = 0
        self.max_mp = 0
        self.mp = 0
        self.max_ap = 0
        self.ap = 0

        self._recalculate_derived_stats(initial=True)

    def get_effective_stat(self, stat_name: str) -> int:
        base_val = getattr(self._stats, stat_name, 0)
        modifier = 0
        if self.equipped_weapon and stat_name in self.equipped_weapon.modifiers:
            modifier += self.equipped_weapon.modifiers[stat_name]
        if self.equipped_armor and stat_name in self.equipped_armor.modifiers:
            modifier += self.equipped_armor.modifiers[stat_name]
        return max(0, base_val + modifier)

    @property
    def stats(self) -> PrimaryStats:
        return self._stats

    @property
    def armor(self) -> float:
        eff_agi = self.get_effective_stat("agility")
        eff_str = self.get_effective_stat("strength")
        base_armor = eff_agi * 0.5 + eff_str * 0.2

        equip_armor = 0
        if self.equipped_armor and "armor" in self.equipped_armor.modifiers:
            equip_armor += self.equipped_armor.modifiers["armor"]
        return base_armor + equip_armor

    @property
    def crit_chance(self) -> float:
        eff_agi = self.get_effective_stat("agility")
        eff_wis = self.get_effective_stat("wisdom")
        base_crit = 0.05
        added_crit = (eff_agi * 0.01) + (eff_wis * 0.005)
        return min(base_crit + added_crit, 0.75)

    @property
    def crit_damage_multiplier(self) -> float:
        eff_int = self.get_effective_stat("intelligence")
        return 1.5 + (eff_int * 0.02)

    @property
    def initiative(self) -> float:
        eff_agi = self.get_effective_stat("agility")
        eff_wis = self.get_effective_stat("wisdom")
        return (eff_agi * 1.5) + (eff_wis * 1.0)

    def equip_item(self, item: Equipment) -> None:
        if item.type == "weapon":
            self.equipped_weapon = item
            self.logger.info(f"{self.name} взял в руки: {item.name}")
        elif item.type == "armor":
            self.equipped_armor = item
            self.logger.info(f"{self.name} надел: {item.name}")
        self._recalculate_derived_stats()

    def unequip_item(self, slot_type: str) -> None:
        if slot_type == "weapon" and self.equipped_weapon:
            self.logger.info(f"{self.name} убрал: {self.equipped_weapon.name}")
            self.equipped_weapon = None
        elif slot_type == "armor" and self.equipped_armor:
            self.logger.info(f"{self.name} снял: {self.equipped_armor.name}")
            self.equipped_armor = None
        self._recalculate_derived_stats()

    def modify_stat(self, stat_name: str, amount: int) -> None:
        if hasattr(self._stats, stat_name):
            old_val = getattr(self._stats, stat_name)
            setattr(self._stats, stat_name, max(0, old_val + amount))
            self._recalculate_derived_stats()

    def _recalculate_derived_stats(self, initial: bool = False) -> None:
        old_max_hp = self.max_hp if not initial else 1
        old_max_mp = self.max_mp if not initial else 1
        hp_ratio = self.hp / old_max_hp if not initial else 1.0
        mp_ratio = self.mp / old_max_mp if not initial else 1.0

        eff_str = self.get_effective_stat("strength")
        eff_wis = self.get_effective_stat("wisdom")
        eff_agi = self.get_effective_stat("agility")

        self.max_hp = 50 + (eff_str * 5)
        self.max_mp = 20 + (eff_wis * 5)

        # Изменено: Усложнение AP - теперь для 4 ОД нужно 15 Ловкости [1]
        self.max_ap = 3 + (eff_agi // 15)

        if initial:
            self.hp = self.max_hp
            self.mp = self.max_mp
            self.ap = self.max_ap
        else:
            self.hp = min(int(self.max_hp * hp_ratio), self.max_hp)
            self.mp = min(int(self.max_mp * mp_ratio), self.max_mp)
            self.ap = min(self.ap, self.max_ap)
