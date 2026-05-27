# test_items.py
import unittest
import os
import json
from src.player import Player, PrimaryStats
from src.items import ItemRegistry, Equipment, Consumable

class TestItemsAndEquipment(unittest.TestCase):
    def setUp(self):
        # Настройка виртуального реестра предметов в памяти
        self.test_dir = "test_items_data"
        self.json_path = os.path.join(self.test_dir, "items.json")
        os.makedirs(self.test_dir, exist_ok=True)

        dummy_items = {
            "test_potion": {
                "name": "Healing Potion",
                "type": "consumable",
                "effect": "heal_hp",
                "value": 20
            },
            "test_sword": {
                "name": "Steel Sword",
                "type": "weapon",
                "modifiers": {"strength": 4}
            },
            "test_mail": {
                "name": "Chain Mail",
                "type": "armor",
                "modifiers": {"armor": 8, "agility": -1}
            }
        }
        with open(self.json_path, "w", encoding="utf-8") as f:
            json.dump(dummy_items, f)

        self.registry = ItemRegistry(self.json_path)
        self.player = Player("Fighter", PrimaryStats(strength=10, agility=10))

    def tearDown(self):
        # Очистка диска
        if os.path.exists(self.test_dir):
            import shutil
            shutil.rmtree(self.test_dir)

    def test_consumable_healing(self):
        potion = self.registry.create_item("test_potion")
        self.assertIsInstance(potion, Consumable)

        # Раним игрока
        self.player.hp = 50
        # Использование зелья восстанавливает 20 HP (50 -> 70)
        success = potion.use(self.player)

        self.assertTrue(success)
        self.assertEqual(self.player.hp, 70)

    def test_equipment_stat_modifiers(self):
        sword = self.registry.create_item("test_sword")
        mail = self.registry.create_item("test_mail")

        # Экипируем меч (+4 силы)
        self.player.equip_item(sword)
        self.assertEqual(self.player.get_effective_stat("strength"), 14) # 10 + 4

        # Экипируем кольчугу (+8 плоской брони, -1 ловкости)
        self.player.equip_item(mail)
        self.assertEqual(self.player.get_effective_stat("agility"), 9) # 10 - 1

        # Проверяем итоговую броню:
        # Ловкость 9 дает 9 * 0.5 = 4.5
        # Сила 14 дает 14 * 0.2 = 2.8
        # Плоский бонус кольчуги = 8
        # Итог: 4.5 + 2.8 + 8 = 15.3
        self.assertAlmostEqual(self.player.armor, 15.3)

    def test_unequip_item(self):
        sword = self.registry.create_item("test_sword")
        self.player.equip_item(sword)
        self.player.unequip_item("weapon")

        # Характеристики должны вернуться к базовым
        self.assertEqual(self.player.get_effective_stat("strength"), 10)


if __name__ == "__main__":
    unittest.main()
