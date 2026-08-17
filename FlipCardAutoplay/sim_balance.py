from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Set, Optional

from models import Player, Enemy, TargetType, EffectType, Element, CardFace, Card, IntentType, EnemyIntent
from engine import Game
from templates import CardFactory

# ---------------------------------------------------------
# Enhanced Telemetry Data Structures
# ---------------------------------------------------------

@dataclass
class FaceStats:
    times_played: int = 0
    actual_damage_dealt: float = 0.0
    effective_block_absorbed: float = 0.0
    kill_damage_prevented: float = 0.0
    tempo_penalty: float = 0.0  # Penalty for Heavy Action (Stone) or Bonus for Free Action (Electricity)

    def get_net_board_impact(self) -> float:
        """Net Board Impact = (Damage Dealt * 0.6) + Effective Block Absorbed + (Kill Damage Prevented * 1.5) - Tempo Penalty"""
        return (self.actual_damage_dealt * 0.6) + self.effective_block_absorbed + (self.kill_damage_prevented * 1.5) - self.tempo_penalty

@dataclass
class SlotStats:
    times_played_in_slot: int = 0
    total_net_board_impact: float = 0.0

@dataclass
class CardTelemetry:
    card_name: str
    times_drawn: int = 0
    times_played: int = 0
    times_flipped_before_play: int = 0
    times_moved_before_play: int = 0
    times_destroyed_by_fire: int = 0
    
    total_end_player_hp: float = 0.0
    games_count: int = 0

    top_face_stats: FaceStats = field(default_factory=FaceStats)
    bottom_face_stats: FaceStats = field(default_factory=FaceStats)
    
    # Hand Slot Index performance (0..9)
    slot_performance: Dict[int, SlotStats] = field(default_factory=dict)
    
    # Contextual Synergy Tracking
    preceded_by_element: Dict[str, SlotStats] = field(default_factory=dict)
    followed_by_element: Dict[str, SlotStats] = field(default_factory=dict)

    def get_total_net_board_impact(self) -> float:
        return self.top_face_stats.get_net_board_impact() + self.bottom_face_stats.get_net_board_impact()

    def get_avg_net_board_impact_per_play(self) -> float:
        return self.get_total_net_board_impact() / self.times_played if self.times_played > 0 else 0.0

    def get_avg_end_player_hp(self) -> float:
        return self.total_end_player_hp / self.games_count if self.games_count > 0 else 0.0

# ---------------------------------------------------------
# Context-Aware Smart Heuristic Bot
# ---------------------------------------------------------

class SmartHeuristicBot:
    """Smart Bot that evaluates combat state and flip decisions:
       - Threat Defense: Flips to Block face if incoming damage > current block.
       - Threat Offense: Flips to Damage face if safe or block is unneeded.
       - Positional Synergy: Rearranges Echo after heavy cards, or Metal after Electricity.
    """

    @staticmethod
    def play_turn(game: Game):
        hand = game.hand.cards
        if not hand:
            return

        # Calculate incoming attack threat for this turn
        incoming_atk = sum(
            e.current_intent.damage 
            for e in game.enemies 
            if e.is_alive and e.current_intent.intent_type in (IntentType.ATTACK, IntentType.ATTACK_DEFEND)
        )
        current_block = game.player.block
        needed_block = max(0, incoming_atk - current_block)

        # 1. Flip Decision Phase based on defense needs & energy
        for i in range(len(hand)):
            card = game.hand.cards[i]
            if game.player.energy < game.get_flip_cost(card):
                continue
            if Element.ICE in card.elements:
                continue

            active_face = card.top       # Active face currently on top
            inactive_face = card.bottom  # Inactive face that would become active if flipped

            should_flip = False

            # High Threat -> Flip if inactive face provides BLOCK while active face does not
            if needed_block > 0:
                if inactive_face.effect_type == EffectType.BLOCK and active_face.effect_type != EffectType.BLOCK:
                    should_flip = True

            # Offense / Safe -> Flip if inactive face provides DAMAGE while active face provides unnecessary block
            if not should_flip and needed_block == 0:
                if inactive_face.effect_type == EffectType.DAMAGE and active_face.effect_type == EffectType.BLOCK:
                    should_flip = True
                elif inactive_face.effect_type == EffectType.DAMAGE and active_face.effect_type == EffectType.DAMAGE:
                    if inactive_face.value > active_face.value:
                        should_flip = True

            if should_flip:
                if game.spend_energy_to_flip(i):
                    if inactive_face.effect_type == EffectType.BLOCK:
                        needed_block = max(0, needed_block - inactive_face.value)

        # 2. Positional Rearrangement Phase (if energy permits)
        hand = game.hand.cards
        for i in range(len(hand) - 1):
            if game.player.energy < game.get_rearrange_cost(hand[i]):
                break
            card_a = hand[i]
            card_b = hand[i + 1]

            # Move Echo from slot 0 to follow a damage card
            if Element.ECHO in card_a.elements:
                game.spend_energy_to_rearrange(i, i + 1)
                hand = game.hand.cards
                continue

            # Place Metal after Electricity for conduction
            if Element.METAL in card_a.elements and Element.ELECTRICITY in card_b.elements:
                game.spend_energy_to_rearrange(i, i + 1)
                hand = game.hand.cards

# ---------------------------------------------------------
# Simulation Harness Engine
# ---------------------------------------------------------

class HeadlessSimulator:
    def __init__(self, deck_factory_list: List[Tuple[str, str, Optional[Set[Element]]]]):
        self.deck_template = deck_factory_list
        self.telemetry: Dict[str, CardTelemetry] = {}

    def _get_telemetry_entry(self, card_id: str) -> CardTelemetry:
        if card_id not in self.telemetry:
            self.telemetry[card_id] = CardTelemetry(card_name=card_id)
        return self.telemetry[card_id]

    def run_batch(self, num_battles: int = 1000) -> Dict[str, float]:
        wins = 0
        total_turns = 0
        total_end_hp = 0.0

        for battle_idx in range(num_battles):
            # Create fresh Deck
            deck = []
            for top_t, bot_t, elems in self.deck_template:
                card = CardFactory.create_card(top_t, bot_t, elements=elems)
                deck.append(card)

            # Create Hero Player & Enemies
            player = Player("Hero", hp=50, starting_energy=3)
            enemies = [
                Enemy("Goblin Guard", 18, [
                    EnemyIntent(IntentType.ATTACK_DEFEND, damage=5, block=4),
                    EnemyIntent(IntentType.DEFEND, damage=0, block=8)
                ]),
                Enemy("Goblin Sniper", 14, [
                    EnemyIntent(IntentType.ATTACK, damage=8, block=0)
                ]),
                Enemy("Hobgoblin Chief", 32, [
                    EnemyIntent(IntentType.DEFEND, damage=0, block=8),
                    EnemyIntent(IntentType.ATTACK, damage=12, block=0)
                ])
            ]

            # SILENT GAME (verbose=False for ultra-fast performance)
            game = Game(player, enemies, deck, verbose=False)
            turn_count = 0
            
            while player.is_alive and any(e.is_alive for e in enemies) and turn_count < 20:
                turn_count += 1
                game.start_turn()

                # Track Draw Telemetry
                for card in game.hand.cards:
                    card_id = f"{card.default_top.name}/{card.default_bottom.name}"
                    self._get_telemetry_entry(card_id).times_drawn += 1

                # Smart Bot plays turn setup
                SmartHeuristicBot.play_turn(game)

                # Record Hand state before Autoplay resolution
                initial_hand = list(game.hand.cards)

                # Track enemy states before card execution to measure kill damage prevention & block absorption
                enemies_before_turn = {e: (e.is_alive, e.hp, e.current_intent) for e in enemies}

                # Interleaved Autoplay Execution with Telemetry Interception
                turn_gen = game.generate_turn_steps()
                for step in turn_gen:
                    if step["type"] == "CARD":
                        card = step["card"]
                        face = step["face"]
                        
                        card_id = f"{card.default_top.name}/{card.default_bottom.name}"
                        telem = self._get_telemetry_entry(card_id)
                        telem.times_played += 1

                        if card.is_flipped:
                            telem.times_flipped_before_play += 1

                        # Slot Index Telemetry
                        slot_idx = initial_hand.index(card) if card in initial_hand else 0
                        if slot_idx not in telem.slot_performance:
                            telem.slot_performance[slot_idx] = SlotStats()
                        telem.slot_performance[slot_idx].times_played_in_slot += 1

                        # Parse exact damage & block metrics from step logs
                        dmg_dealt = 0.0
                        block_added = 0.0
                        kill_prevented = 0.0

                        for log in step.get("logs", []):
                            if "Dealt" in log:
                                parts = log.split("Dealt ")
                                if len(parts) > 1:
                                    dmg_dealt += float(parts[1].split(" dmg")[0])
                            elif "Added" in log:
                                parts = log.split("Added ")
                                if len(parts) > 1:
                                    block_added += float(parts[1].split(" Block")[0])

                        # Check if any enemy was killed by this card and prevented an attack
                        for e in enemies:
                            was_alive, hp_b, intent = enemies_before_turn[e]
                            if was_alive and not e.is_alive and intent.intent_type in (IntentType.ATTACK, IntentType.ATTACK_DEFEND):
                                kill_prevented += float(intent.damage)
                                enemies_before_turn[e] = (False, 0, intent) # mark handled

                        # Tempo Penalty Accounting:
                        # Heavy Action (Stone): Penalty of 4.5 pts because it forces an extra enemy turn!
                        # Free Action (Electricity): Bonus of -3.5 pts (negative penalty) for skipping an enemy turn!
                        tempo_penalty = 0.0
                        if Element.STONE in card.elements:
                            tempo_penalty = 4.5
                        elif Element.ELECTRICITY in card.elements:
                            tempo_penalty = -3.5  # Free action bonus

                        # ACCURATE PHYSICAL FACE TRACKING: Match face with default_top vs default_bottom
                        is_default_top = (face == card.default_top)
                        target_face_stats = telem.top_face_stats if is_default_top else telem.bottom_face_stats
                        target_face_stats.times_played += 1
                        target_face_stats.actual_damage_dealt += dmg_dealt
                        target_face_stats.kill_damage_prevented += kill_prevented
                        target_face_stats.effective_block_absorbed += block_added
                        target_face_stats.tempo_penalty += tempo_penalty

                        # Board Rating Net Impact with Action Tempo Accounting
                        step_board_impact = (dmg_dealt * 0.6) + block_added + (kill_prevented * 1.5) - tempo_penalty
                        telem.slot_performance[slot_idx].total_net_board_impact += step_board_impact

                        # Preceded & Followed Element Telemetry
                        if slot_idx > 0 and slot_idx - 1 < len(initial_hand):
                            prev_c = initial_hand[slot_idx - 1]
                            for elem in prev_c.elements:
                                e_name = elem.name
                                if e_name not in telem.preceded_by_element:
                                    telem.preceded_by_element[e_name] = SlotStats()
                                telem.preceded_by_element[e_name].times_played_in_slot += 1
                                telem.preceded_by_element[e_name].total_net_board_impact += step_board_impact

                        if slot_idx < len(initial_hand) - 1:
                            next_c = initial_hand[slot_idx + 1]
                            for elem in next_c.elements:
                                e_name = elem.name
                                if e_name not in telem.followed_by_element:
                                    telem.followed_by_element[e_name] = SlotStats()
                                telem.followed_by_element[e_name].times_played_in_slot += 1
                                telem.followed_by_element[e_name].total_net_board_impact += step_board_impact

            if player.is_alive and not any(e.is_alive for e in enemies):
                wins += 1

            end_hp = max(0, player.hp)
            total_end_hp += end_hp
            total_turns += turn_count

            # Record final End HP for all cards in deck
            for top_t, bot_t, _ in self.deck_template:
                card_id = f"{CardFactory.create_card(top_t, bot_t).default_top.name}/{CardFactory.create_card(top_t, bot_t).default_bottom.name}"
                t_entry = self._get_telemetry_entry(card_id)
                t_entry.total_end_player_hp += end_hp
                t_entry.games_count += 1

        return {
            "win_rate": (wins / num_battles) * 100.0,
            "avg_turns": total_turns / num_battles,
            "avg_end_hp": total_end_hp / num_battles
        }

    def print_report(self, summary: Dict[str, float]):
        print("\n" + "="*85)
        print(f"   FAST HEADLESS BALANCE & BOARD STATE VALUE REPORT (SILENT MODE)")
        print("="*85)
        print(f"Battles Run: 1,000 | Win Rate: {summary['win_rate']:.1f}% | Avg End Player HP: {summary['avg_end_hp']:.1f}/50 | Avg Turns: {summary['avg_turns']:.2f}\n")

        print("-" * 85)
        print(f"{'CARD IDENTIFIER':<25} | {'FLIPS':<5} | {'NET BOARD VAL':<13} | {'AVG END HP':<10} | {'DEFAULT TOP':<14} | {'DEFAULT BOT'}")
        print("-" * 85)

        for card_id, t in self.telemetry.items():
            avg_impact = t.get_avg_net_board_impact_per_play()
            avg_end_hp = t.get_avg_end_player_hp()
            
            top_p = t.top_face_stats.times_played
            top_hp = t.top_face_stats.get_net_board_impact() / top_p if top_p > 0 else 0.0

            bot_p = t.bottom_face_stats.times_played
            bot_hp = t.bottom_face_stats.get_net_board_impact() / bot_p if bot_p > 0 else 0.0

            print(f"{card_id:<25} | {t.times_flipped_before_play:<5} | {avg_impact:<13.1f} | {avg_end_hp:<10.1f} | {top_p}x ({top_hp:.1f}) | {bot_p}x ({bot_hp:.1f})")

        print("\n" + "="*85)
        print("   DETAILED POSITION & CONTEXTUAL BOARD STATE TELEMETRY")
        print("="*85)

        for card_id, t in self.telemetry.items():
            print(f"\n>>> CARD: {card_id}")
            # Slot breakdown
            slot_strs = []
            for s_idx in sorted(t.slot_performance.keys()):
                st = t.slot_performance[s_idx]
                avg = st.total_net_board_impact / st.times_played_in_slot if st.times_played_in_slot > 0 else 0.0
                slot_strs.append(f"Slot {s_idx}: +{avg:.1f} pts ({st.times_played_in_slot}x)")
            print(f"  - Net Board Value by Slot Index: " + " | ".join(slot_strs))

            # Preceded by element synergy breakdown
            if t.preceded_by_element:
                prec_strs = []
                for e_name, st in t.preceded_by_element.items():
                    avg = st.total_net_board_impact / st.times_played_in_slot if st.times_played_in_slot > 0 else 0.0
                    prec_strs.append(f"After [{e_name}]: +{avg:.1f} pts ({st.times_played_in_slot}x)")
                print(f"  - Synergy After Element:          " + " | ".join(prec_strs))

            # Followed by element synergy breakdown
            if t.followed_by_element:
                foll_strs = []
                for e_name, st in t.followed_by_element.items():
                    avg = st.total_net_board_impact / st.times_played_in_slot if st.times_played_in_slot > 0 else 0.0
                    foll_strs.append(f"Before [{e_name}]: +{avg:.1f} pts ({st.times_played_in_slot}x)")
                print(f"  - Synergy Before Element:         " + " | ".join(foll_strs))

# ---------------------------------------------------------
# Entry Point
# ---------------------------------------------------------

if __name__ == "__main__":
    test_deck = [
        ("boulder", "fortress", {Element.STONE}),
        ("echo_strike", "echo_defend", {Element.ECHO}),
        ("spark", "jolt_defend", {Element.ELECTRICITY}),
        ("strike", "panic_defend", {Element.METAL}),
        ("swarm_strike", "swarm_defend", {Element.SWARM}),
        ("swarm_strike", "swarm_defend", {Element.SWARM}),
        ("strike", "defend", {Element.FIRE}),
        ("defend", "sweep", {Element.VINE}),
        ("defend", "strike", {Element.WATER}),
        ("sweep", "snipe", None)
    ]

    sim = HeadlessSimulator(test_deck)
    summary = sim.run_batch(num_battles=1000)
    sim.print_report(summary)
