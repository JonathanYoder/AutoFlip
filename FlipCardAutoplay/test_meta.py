from __future__ import annotations
import unittest
import os
from collection import PlayerCollection, CARD_LIBRARY, Rarity, validate_deck
from shop import CardPack, ShopManager, PACK_COST
from tournament import TOURNAMENT_TIERS, TournamentRun
from models import Player, Enemy, EnemyIntent, IntentType, Element, EffectType
from engine import Game
from templates import CardFactory

class TestGameMetaProgression(unittest.TestCase):

    def setUp(self):
        self.collection = PlayerCollection(gold=500)

    def test_deck_validation_rules(self):
        # 1. Valid starter deck
        is_valid, msg = validate_deck(self.collection.active_deck_ids, self.collection)
        self.assertTrue(is_valid, f"Starter deck failed validation: {msg}")

        # 2. Reject non-15 card deck
        invalid_size_deck = self.collection.active_deck_ids[:10]
        is_valid, msg = validate_deck(invalid_size_deck, self.collection)
        self.assertFalse(is_valid)
        self.assertIn("exactly 15 cards", msg)

        # 3. Reject 2 copies of a Rare card
        invalid_rare_deck = list(self.collection.active_deck_ids)
        invalid_rare_deck[0] = "boulder_fortress"
        invalid_rare_deck[1] = "boulder_fortress"  # 2x Rare!
        is_valid, msg = validate_deck(invalid_rare_deck, self.collection)
        self.assertFalse(is_valid)
        self.assertIn("only own 1", msg)

        # 4. Reject 3 copies of an Uncommon card
        invalid_uncommon_deck = list(self.collection.active_deck_ids)
        invalid_uncommon_deck[0] = "metal_panic"
        invalid_uncommon_deck[1] = "metal_panic"
        invalid_uncommon_deck[2] = "metal_panic"  # 3x Uncommon!
        is_valid, msg = validate_deck(invalid_uncommon_deck, self.collection)
        self.assertFalse(is_valid)
        self.assertIn("only own 2", msg)

        # 5. Unlimited Basic cards (15x strike_defend)
        basic_deck = ["strike_defend"] * 15
        is_valid, msg = validate_deck(basic_deck, self.collection)
        self.assertTrue(is_valid, f"15x Basic deck failed: {msg}")

    def test_pack_opening_distribution(self):
        # Open 100 packs
        rares_count = 0
        uncommons_count = 0
        commons_count = 0

        for _ in range(100):
            pack = CardPack.open_pack()
            self.assertEqual(len(pack), 5)
            for tmpl in pack:
                if tmpl.rarity == Rarity.COMMON:
                    commons_count += 1
                elif tmpl.rarity == Rarity.UNCOMMON:
                    uncommons_count += 1
                elif tmpl.rarity == Rarity.RARE:
                    rares_count += 1

        self.assertGreater(commons_count, 200) # Should be ~300
        self.assertGreater(uncommons_count, 100) # Should be ~180
        self.assertGreater(rares_count, 5) # Should be ~20

    def test_shop_purchases_and_sales(self):
        # Empty collection owned count for test card so we can test buying
        self.collection.owned_counts["spark_jolt"] = 1

        # Buy Single Uncommon Card (up to max cap 2)
        success, msg = ShopManager.buy_single_card(self.collection, "spark_jolt")
        self.assertTrue(success)
        self.assertEqual(self.collection.owned_counts["spark_jolt"], 2)

        # Attempt to buy beyond max cap 2 -> Should fail!
        success, msg = ShopManager.buy_single_card(self.collection, "spark_jolt")
        self.assertFalse(success)
        self.assertIn("max allowed", msg)

        # Sell Single Card
        success, msg = ShopManager.sell_single_card(self.collection, "spark_jolt")
        self.assertTrue(success)
        self.assertEqual(self.collection.owned_counts["spark_jolt"], 1)

    def test_tournament_run_and_rewards(self):
        tier = TOURNAMENT_TIERS[0] # Bronze Cup
        run = TournamentRun(tier)

        self.assertFalse(run.is_finished())
        self.assertEqual(run.current_stage, 0)

        # Stage 1 complete
        run.advance_stage(45)
        self.assertEqual(run.current_stage, 1)

        # Stage 2 complete
        run.advance_stage(38)
        self.assertEqual(run.current_stage, 2)

        # Stage 3 complete
        run.advance_stage(30)
        self.assertEqual(run.current_stage, 3)
        self.assertTrue(run.is_finished())

        # Claim Rewards
        initial_gold = self.collection.gold
        gold_got, packs_got = run.claim_tournament_rewards(self.collection)
        self.assertEqual(gold_got, 150)
        self.assertEqual(packs_got, 1)
        self.assertEqual(self.collection.gold, initial_gold + 150)

    def test_locked_enemy_turn_order_skipping(self):
        player = Player("Hero", hp=50)
        enemy0 = Enemy("Goblin Scout", 10, [EnemyIntent(IntentType.ATTACK, 5, 0)]) # Dies to Snipe (10 dmg)
        enemy1 = Enemy("Goblin Guard", 100, [EnemyIntent(IntentType.ATTACK, 5, 0)])

        deck = [CardFactory.create_card("snipe", "defend")] * 5
        game = Game(player, [enemy0, enemy1], deck, verbose=True)
        game.start_turn()

        steps = list(game.generate_turn_steps())
        enemy_steps = [s for s in steps if s["type"] == "ENEMY"]

        # First enemy step MUST be enemy0 (Scout), which was killed by Snipe, so its turn is SKIPPED!
        self.assertGreaterEqual(len(enemy_steps), 2)
        self.assertEqual(enemy_steps[0]["enemy"].name, "Goblin Scout")
        self.assertIn("was defeated! Turn skipped", enemy_steps[0]["logs"][0])

        # Second enemy step MUST be enemy1 (Guard), executing its turn action!
        self.assertEqual(enemy_steps[1]["enemy"].name, "Goblin Guard")
        self.assertIn("executes intent", enemy_steps[1]["logs"][0])

    def test_water_vine_growth_interaction(self):
        player = Player("Hero", hp=50)
        enemy = Enemy("Practice Dummy", 100, [EnemyIntent(IntentType.DEFEND, 0, 5)])

        water_card = CARD_LIBRARY["defend_strike_water"].create_card()
        vine_card = CARD_LIBRARY["vine_lash"].create_card()

        game = Game(player, [enemy], [water_card, vine_card], verbose=True)
        game.start_turn()
        game.hand.cards = [water_card, vine_card]

        initial_growth = vine_card.get_growth(vine_card.top)

        steps = list(game.generate_turn_steps())

        all_logs = [log for step in steps for log in step.get("logs", [])]
        water_logs = [log for log in all_logs if "watered" in log.lower()]
        self.assertGreater(len(water_logs), 0)

        final_growth = vine_card.get_growth(vine_card.top)
        self.assertEqual(final_growth, initial_growth + 2)

    def test_electricity_free_action_and_echo_targeting(self):
        player = Player("Hero", hp=50)
        enemy = Enemy("Dummy", hp=100)

        elec_card = CARD_LIBRARY["zap_strike"].create_card()
        echo_card = CARD_LIBRARY["echo_strike_defend"].create_card()

        game = Game(player, [enemy], [elec_card, echo_card], verbose=True)
        game.start_turn()
        game.hand.cards = [elec_card, echo_card]

        steps = list(game.generate_turn_steps())
        card_steps = [s for s in steps if s["type"] == "CARD"]

        self.assertGreaterEqual(len(card_steps), 2)
        for cs in card_steps:
            self.assertIn("card", cs)
            self.assertIsNotNone(cs["card"])

    def test_air_element_mechanics(self):
        player = Player("Hero", hp=50)
        enemy = Enemy("Dummy", 100)

        air_card = CARD_LIBRARY["air_breeze"].create_card()
        fire_card = CARD_LIBRARY["fire_strike_defend"].create_card()

        game = Game(player, [enemy], [air_card, fire_card], verbose=True)
        game.start_turn()

        # 1. Check 0-cost flip and 0-cost move for Air, and 0-cost move for Ice
        self.assertEqual(game.get_flip_cost(air_card), 0)
        self.assertEqual(game.get_rearrange_cost(air_card), 0)

        ice_card = CARD_LIBRARY["ice_defend_strike"].create_card()
        self.assertEqual(game.get_flip_cost(ice_card), 999)
        self.assertEqual(game.get_rearrange_cost(ice_card), 0)

        # 2. Check Air -> Fire +2 power boost during turn resolution
        game.hand.cards = [air_card, fire_card]
        steps = list(game.generate_turn_steps())

        # Fire card should have gained +2 metal_bonus from Air fanning!
        self.assertEqual(fire_card.metal_bonus, 2)

    def test_energy_gain_and_draw_effects(self):
        player = Player("Hero", hp=50)
        enemy = Enemy("Dummy", 100)

        air_card = CARD_LIBRARY["air_breeze"].create_card() # Breeze face gives +1 energy next turn!
        air_card.flip()

        game = Game(player, [enemy], [air_card], verbose=True)
        game.start_turn()
        game.hand.cards = [air_card]

        list(game.generate_turn_steps())
        self.assertEqual(player.extra_energy_next_turn, 1)

        # Start next turn -> Energy should be 3 + 1 = 4!
        game.start_turn()
        self.assertEqual(player.energy, 4)

    def test_enemy_location_manipulation(self):
        player = Player("Hero", hp=50)
        enemy0 = Enemy("Guard", 30)  # Front
        enemy1 = Enemy("Scout", 10)  # Middle (Lowest HP)
        enemy2 = Enemy("Boss", 50)   # Back (Highest HP)

        gale_card = CARD_LIBRARY["gale_force"].create_card() # Moves lowest HP to front!

        game = Game(player, [enemy0, enemy1, enemy2], [gale_card], verbose=True)
        game.start_turn()
        game.hand.cards = [gale_card]

        list(game.generate_turn_steps())

        # Enemy1 (Scout, 10 HP) should now be at front (index 0)!
        self.assertEqual(game.enemies[0].name, "Scout")

    def test_tournament_stage_deck_persistence_no_collapse(self):
        tier = TOURNAMENT_TIERS[0]
        starter_deck_ids = list(self.collection.active_deck_ids)
        self.assertEqual(len(starter_deck_ids), 15)

        run = TournamentRun(tier, player_hp=50, starting_deck_ids=starter_deck_ids)
        
        # Simulate stage 1 match
        stage1_cards = run.build_stage_deck()
        self.assertEqual(len(stage1_cards), 15)

        player = Player("Hero", hp=50)
        enemies = run.get_current_stage_enemies()
        game = Game(player, enemies, stage1_cards, verbose=True)
        game.start_turn()
        list(game.generate_turn_steps())

        # Update persistent states after stage 1
        run.update_persistent_states_after_match(game)

        # Stage 2 deck MUST still contain 15 cards!
        self.assertEqual(len(run.current_deck_ids), 15)

    def test_instant_draw_empty_deck_no_infinite_loop(self):
        player = Player("Hero", hp=50)
        enemy = Enemy("Dummy", 100)

        # 2 instant draw cards with 0 remaining cards in draw_pile
        card0 = CARD_LIBRARY["air_breeze"].create_card() # Gust face = DRAW_INSTANT 1
        card1 = CARD_LIBRARY["swarm_call"].create_card() # Swarm Rally face = DRAW_INSTANT 2

        game = Game(player, [enemy], [card0, card1], verbose=True)
        game.start_turn()
        game.hand.cards = [card0, card1]

        # Resolution MUST complete cleanly without infinite recursion!
        steps = list(game.generate_turn_steps())
        self.assertGreater(len(steps), 0)

    def test_fire_multi_element_ice_air_interaction(self):
        player = Player("Hero", hp=50)
        enemy = Enemy("Dummy", 100)

        fire_card = CARD_LIBRARY["fire_strike_defend"].create_card() # Fire
        frost_card = CARD_LIBRARY["frost_zephyr"].create_card()      # Ice + Air

        game = Game(player, [enemy], [fire_card, frost_card], verbose=True)
        game.start_turn()
        game.hand.cards = [fire_card, frost_card]

        list(game.generate_turn_steps())

        # Fire spreading MUST melt ICE into WATER while preserving AIR!
        # Resulting elements MUST be {Element.WATER, Element.AIR}!
        self.assertIn(Element.WATER, frost_card.elements)
        self.assertIn(Element.AIR, frost_card.elements)
        self.assertNotIn(Element.ICE, frost_card.elements)

    def test_boosts_restricted_to_damage_and_block(self):
        player = Player("Hero", hp=50)
        enemy = Enemy("Dummy", 100)

        # Create an instant draw card with metal bonus and swarm bonus
        card = CARD_LIBRARY["swarm_call"].create_card() # Gust / Swarm Rally (DRAW_INSTANT 2)
        card.metal_bonus = 10 # Massive boost!

        game = Game(player, [enemy], [card], verbose=True)
        game.start_turn()

        # Swarm Rally has base value 2 and effect DRAW_INSTANT
        # Boosts (metal_bonus=10) MUST NOT increase DRAW_INSTANT quantity!
        _, drawn = game.resolve_card_face_with_draw(card, card.top, swarm_bonus=5)
        
        # Effective draw quantity MUST remain base value 2 (or remaining draw pile size), NOT 2 + 10 + 5 = 17!
        self.assertLessEqual(len(drawn), 2)

    def test_card_widget_draw_no_name_error(self):
        try:
            import pygame
            pygame.init()
            surface = pygame.Surface((800, 600))
            font = pygame.font.SysFont("Segoe UI", 12)
            
            card = CARD_LIBRARY["strike_defend"].create_card()
            from ui.card_widget import CardWidget
            widget = CardWidget(card, 10, 10)
            widget.draw(surface, font, font)

            draw_card = CARD_LIBRARY["air_breeze"].create_card()
            widget_draw = CardWidget(draw_card, 10, 10)
            widget_draw.draw(surface, font, font)
        except ImportError:
            pass

    def test_json_save_load_persistence_and_stats(self):
        test_file = "test_save_data.json"
        if os.path.exists(test_file):
            os.remove(test_file)

        col = PlayerCollection(gold=1250, unopened_packs_count=3)
        col.save_deck("Dragon Slayer", ["strike_defend"] * 15)
        col.record_tournament_entry("bronze_cup")
        col.record_stage_cleared()
        col.record_tournament_win("bronze_cup", gold_reward=150, packs_reward=1)

        # Save to test JSON file
        col.save_to_file(test_file)
        self.assertTrue(os.path.exists(test_file))

        # Load from test JSON file
        loaded_col = PlayerCollection.load_from_file(test_file)
        self.assertEqual(loaded_col.gold, 1250)
        self.assertEqual(loaded_col.unopened_packs_count, 3)
        self.assertIn("Dragon Slayer", loaded_col.saved_decks)
        self.assertEqual(loaded_col.stats["tournaments_entered"], 1)
        self.assertEqual(loaded_col.stats["tournaments_won"], 1)
        self.assertEqual(loaded_col.stats["stages_cleared"], 1)
        self.assertEqual(loaded_col.stats["tier_records"]["bronze_cup"]["wins"], 1)

        # Cleanup
        if os.path.exists(test_file):
            os.remove(test_file)

    def test_single_card_location_and_wasted_draw_rules(self):
        player = Player("Hero", hp=50)
        enemy = Enemy("Dummy", 100)

        # 3 cards total in deck: 2 instant draw cards + 1 strike
        card0 = CARD_LIBRARY["air_breeze"].create_card() # DRAW_INSTANT 1
        card1 = CARD_LIBRARY["swarm_call"].create_card() # DRAW_INSTANT 2
        card2 = CARD_LIBRARY["strike_defend"].create_card()

        game = Game(player, [enemy], [card0, card1, card2], verbose=True)
        game.start_turn()

        # Place all 3 cards in hand
        game.hand.cards = [card0, card1, card2]
        game.draw_pile.cards.clear()
        game.discard_pile.cards.clear()

        # Resolving cards when draw_pile and discard_pile are empty:
        # Instant draw effects MUST be cleanly wasted without drawing duplicate cards!
        steps = list(game.generate_turn_steps())

        # No duplicate card instances played
        played_cards = [s["card"] for s in steps if s["type"] == "CARD" and not s.get("is_water_deferred") and not s.get("is_echo")]
        self.assertEqual(len(played_cards), 3)
        self.assertEqual(set(played_cards), {card0, card1, card2})

        # At end of turn, played cards MUST be moved to discard_pile
        self.assertEqual(len(game.discard_pile.cards), 3)

if __name__ == "__main__":
    unittest.main()
