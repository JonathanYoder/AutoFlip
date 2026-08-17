from __future__ import annotations
import random
from typing import List, Optional, Tuple, Dict, Any

from models import Card, CardFace, Player, Enemy, IntentType, Element, EffectType, TargetType

class Deck:
    def __init__(self, cards: Optional[List[Card]] = None):
        self.cards: List[Card] = cards if cards is not None else []

    def shuffle(self):
        random.shuffle(self.cards)

    def draw(self) -> Optional[Card]:
        if self.cards:
            return self.cards.pop(0)
        return None

    def add_card(self, card: Card):
        self.cards.append(card)

    @property
    def is_empty(self) -> bool:
        return len(self.cards) == 0

    def __len__(self) -> int:
        return len(self.cards)

class Hand:
    def __init__(self):
        self.cards: List[Card] = []

    def add_card(self, card: Card):
        self.cards.append(card)

    def remove_card(self, index: int) -> Optional[Card]:
        if 0 <= index < len(self.cards):
            return self.cards.pop(index)
        return None

    def swap_cards(self, idx1: int, idx2: int) -> bool:
        if 0 <= idx1 < len(self.cards) and 0 <= idx2 < len(self.cards):
            self.cards[idx1], self.cards[idx2] = self.cards[idx2], self.cards[idx1]
            return True
        return False

    def clear(self) -> List[Card]:
        c = self.cards
        self.cards = []
        return c

    def __len__(self) -> int:
        return len(self.cards)

class Game:
    def __init__(self, player: Player, enemies: List[Enemy], deck_cards: List[Card], verbose: bool = True):
        self.player = player
        self.enemies: List[Enemy] = list(enemies)
        self.draw_pile = Deck(list(deck_cards))
        self.discard_pile = Deck()
        self.destroyed_pile = Deck()
        self.hand = Hand()
        self.verbose = verbose
        self.turn_count = 0
        self.action_logs: List[str] = []
        self.active_actor = None
        self.active_card: Optional[Card] = None
        self.log_history: List[str] = []

        self.draw_pile.shuffle()

    def _log(self, msg: str):
        if self.verbose:
            self.action_logs.append(msg)

    def clean_dead_enemies(self):
        """Removes defeated 0 HP enemies immediately so they don't linger on screen or block slots!"""
        defeated = [e for e in self.enemies if not e.is_alive]
        for de in defeated:
            self._log(f"  -> Enemy '{de.name}' was slain!")
            self.enemies.remove(de)

    def get_flip_cost(self, card: Card) -> int:
        if Element.ICE in card.elements:
            return 999  # Ice locks flip
        if Element.AIR in card.elements:
            return 0    # Air costs 0 to flip
        return 1

    def get_rearrange_cost(self, card: Card) -> int:
        if Element.ICE in card.elements:
            return 0    # Ice slides effortlessly! Costs 0 to move
        if Element.AIR in card.elements:
            return 0    # Air costs 0 to move
        return 1

    def spend_energy_to_flip(self, hand_index: int) -> bool:
        if 0 <= hand_index < len(self.hand.cards):
            card = self.hand.cards[hand_index]
            cost = self.get_flip_cost(card)
            if self.player.energy >= cost:
                if card.flip():
                    self.player.energy -= cost
                    self._log(f"Player spent {cost} energy to flip '{card.top.name}'.")
                    return True
        return False

    def spend_energy_to_rearrange(self, from_index: int, to_index: int) -> bool:
        if 0 <= from_index < len(self.hand.cards) and 0 <= to_index < len(self.hand.cards):
            card = self.hand.cards[from_index]
            cost = self.get_rearrange_cost(card)
            if self.player.energy >= cost:
                if self.hand.swap_cards(from_index, to_index):
                    self.player.energy -= cost
                    self._log(f"Player spent {cost} energy to move '{card.top.name}' from slot {from_index} to {to_index}.")
                    return True
        return False

    def try_draw_card(self) -> Optional[Card]:
        """Draws 1 card from draw pile. If draw pile is empty, reshuffles discard pile into draw pile.
           If draw pile is STILL empty (all cards in deck are currently in hand/play), returns None.
        """
        if self.draw_pile.is_empty:
            if not self.discard_pile.is_empty:
                self._log("Reshuffling discard pile into draw pile...")
                while not self.discard_pile.is_empty:
                    self.draw_pile.add_card(self.discard_pile.draw())
                self.draw_pile.shuffle()

        if not self.draw_pile.is_empty:
            return self.draw_pile.draw()
        return None

    def start_turn(self):
        self.turn_count += 1
        self._log(f"\n=== TURN {self.turn_count} START ===")

        # Clean any dead enemies from previous turn
        self.clean_dead_enemies()

        # 1. Reset Block & Apply Energy (3 + extra_energy_next_turn)
        self.player.block = 0
        for e in self.enemies:
            e.block = 0
        self.player.energy = 3 + self.player.extra_energy_next_turn
        self.player.extra_energy_next_turn = 0

        # 2. Determine Draw Amount
        draw_count = self.player.draw_amount + self.player.extra_draws_next_turn
        self.player.extra_draws_next_turn = 0

        # 3. Discard remaining hand cards from previous turn
        while self.hand.cards:
            c = self.hand.cards.pop(0)
            if c.is_destroyed:
                self.destroyed_pile.add_card(c)
            else:
                self.discard_pile.add_card(c)

        # 4. Draw Cards up to maximum 10 hand size limit
        for _ in range(draw_count):
            if len(self.hand.cards) >= 10:
                break
            card = self.try_draw_card()
            if card:
                self.hand.add_card(card)

    def resolve_turn(self):
        """Executes current turn completely synchronously (convenience wrapper around generator)."""
        for _ in self.generate_turn_steps():
            pass

    def generate_turn_steps(self):
        """Yields step-by-step resolution dictionary events for animated playback."""
        cards_to_play = list(self.hand.cards)

        # Lock in living enemy turn order queue at start of resolution
        enemy_turn_queue = [e for e in self.enemies if e.is_alive]
        pending_water_effects: list[tuple[Card, CardFace]] = []
        previous_card: Optional[Card] = None
        previous_card_effective_val: int = 0

        # Calculate Swarm group bonuses for contiguous SWARM cards in initial hand
        active_hand_cards = [c for c in cards_to_play if not c.is_destroyed]
        swarm_bonuses = {}
        curr_group = []
        for c in active_hand_cards:
            if Element.SWARM in c.elements:
                curr_group.append(c)
            else:
                if curr_group:
                    b_val = 2 * (len(curr_group) - 1)
                    for gc in curr_group:
                        swarm_bonuses[gc] = b_val
                    curr_group = []
        if curr_group:
            b_val = 2 * (len(curr_group) - 1)
            for gc in curr_group:
                swarm_bonuses[gc] = b_val

        while cards_to_play or enemy_turn_queue:
            is_free_action = False

            # 1. Resolve 1 Player Card (if any remaining in cards_to_play)
            if cards_to_play:
                card = cards_to_play.pop(0)
                self.active_card = card
                if card.is_destroyed:
                    if card in self.hand.cards:
                        self.hand.cards.remove(card)
                        self.destroyed_pile.add_card(card)
                    continue # Card was incinerated by Fire earlier in this turn

                is_free_action = (Element.ELECTRICITY in card.elements)

                # Fetch precomputed Swarm group bonus
                s_bonus = swarm_bonuses.get(card, 0)

                # 1. Resolve pending secondary Water Bottom Face (Watering neighboring Vine card)
                if pending_water_effects:
                    for w_card, w_face in pending_water_effects:
                        w_s_bonus = swarm_bonuses.get(w_card, 0)
                        logs = self.resolve_card_face(w_card, w_face, is_deferred=True, swarm_bonus=w_s_bonus)
                        
                        # Secondary water face impacts neighboring Vine card!
                        if Element.VINE in card.elements:
                            card.add_growth(card.top, 2)
                            if Element.WATER in card.elements:
                                card.add_growth(card.bottom, 2) # Both sides grow if VINE + WATER!
                                water_msg = f"  [Water+Vine Dual Element] Secondary Water face '{w_face.name}' watered dual card '{card.top.name}' (+2 Growth to BOTH sides)!"
                            else:
                                water_msg = f"  [Water Element] Secondary Water face '{w_face.name}' watered Vine card '{card.top.name}' (+2 Growth added to active face)!"
                            self._log(water_msg)
                            logs.append(water_msg)

                        yield {"type": "CARD", "card": card, "face": w_face, "logs": logs, "is_water_deferred": True}
                    pending_water_effects.clear()

                # 2. Resolve current card Top Face (with instant draw support)
                logs, drawn_cards = self.resolve_card_face_with_draw(card, card.top, swarm_bonus=s_bonus)
                if drawn_cards:
                    cards_to_play.extend(drawn_cards)
                    d_msg = f"  [Instant Draw] Drew +{len(drawn_cards)} additional card(s) into current turn resolution!"
                    self._log(d_msg)
                    logs.append(d_msg)
                    yield {"type": "DRAW", "drawn_cards": drawn_cards, "logs": [d_msg]}

                side_growth = card.get_growth(card.top)
                curr_effective_val = card.top.value + side_growth + card.metal_bonus + s_bonus

                # Remove any defeated enemies after card resolution
                self.clean_dead_enemies()

                # 2b. Water deferral (secondary water effect deferred to trigger with next card)
                if Element.WATER in card.elements:
                    self._log(f"  [Water Element] Secondary Bottom Face '{card.bottom.name}' deferred -> Will trigger when next card resolves!")
                    pending_water_effects.append((card, card.bottom))

                # 2c. Air element fans neighboring Fire card (+2 power boost)
                if Element.AIR in card.elements:
                    active_next = [c for c in cards_to_play if not c.is_destroyed]
                    if active_next:
                        next_card = active_next[0]
                        if Element.FIRE in next_card.elements:
                            next_card.metal_bonus += 2
                            air_msg = f"  [Air Element] Fanning flame! Air card '{card.top.name}' empowered trailing Fire card '{next_card.top.name}' (+2 Power)!"
                            self._log(air_msg)
                            logs.append(air_msg)

                # 2d. Fire element spreads heat to neighboring card!
                if Element.FIRE in card.elements:
                    active_next = [c for c in cards_to_play if not c.is_destroyed]
                    if active_next:
                        next_card = active_next[0]
                        if Element.AIR in next_card.elements and Element.ICE not in next_card.elements:
                            fire_msg = f"  [Fire Element] Spreading flame! Fire card '{card.top.name}' attempted to ignite Air card '{next_card.top.name}', but Air is immune to Fire!"
                            self._log(fire_msg)
                            logs.append(fire_msg)
                        else:
                            f_logs = self.apply_fire_spread(next_card)
                            for fl in f_logs:
                                self._log(fl)
                                logs.append(fl)

                # 2e. Echo element replays previous card's effect!
                if Element.ECHO in card.elements:
                    if previous_card is not None:
                        echo_val = max(1, previous_card_effective_val // 2)
                        echo_logs = self.resolve_card_face(previous_card, previous_card.top, swarm_bonus=0, custom_value=echo_val)
                        e_msg = f"  [Echo Element] Resonance! Echoed previous card '{previous_card.top.name}' at 50% power ({echo_val})!"
                        self._log(e_msg)
                        echo_logs.append(e_msg)
                        self.clean_dead_enemies()
                        yield {"type": "CARD", "card": card, "face": previous_card.top, "logs": echo_logs, "is_echo": True}
                    else:
                        e_msg = "  [Echo Element] Resonance attempted, but no previous card existed to echo!"
                        self._log(e_msg)
                        logs.append(e_msg)

                # 2f. Stone element triggers 2 immediate enemy turns!
                if Element.STONE in card.elements:
                    for _ in range(2):
                        if enemy_turn_queue:
                            stone_enemy = enemy_turn_queue.pop(0)
                            if not stone_enemy.is_alive:
                                s_msg = f"{stone_enemy.name} was defeated! Turn skipped."
                                self._log(s_msg)
                                yield {"type": "ENEMY", "enemy": stone_enemy, "logs": [s_msg]}
                            else:
                                e_logs = self.resolve_enemy_intent(stone_enemy)
                                st_msg = f"  [Stone Element] Heavy action! Stone card '{card.top.name}' triggered immediate enemy turn for '{stone_enemy.name}'!"
                                self._log(st_msg)
                                e_logs.append(st_msg)
                                yield {"type": "ENEMY", "enemy": stone_enemy, "logs": e_logs}

                previous_card = card
                previous_card_effective_val = curr_effective_val

                yield {"type": "CARD", "card": card, "face": card.top, "logs": logs}

            # 2. Resolve 1 Interleaved Enemy Action (unless card was a Free Action like Electricity!)
            if enemy_turn_queue and not is_free_action:
                enemy = enemy_turn_queue.pop(0)
                self.active_card = None
                if not enemy.is_alive:
                    s_msg = f"{enemy.name} was defeated! Turn skipped."
                    self._log(s_msg)
                    yield {"type": "ENEMY", "enemy": enemy, "logs": [s_msg]}
                else:
                    logs = self.resolve_enemy_intent(enemy)
                    yield {"type": "ENEMY", "enemy": enemy, "logs": logs}

        # 3. Resolve any leftover deferred water effects at end of player turn
        if pending_water_effects:
            for w_card, w_face in pending_water_effects:
                w_s_bonus = swarm_bonuses.get(w_card, 0)
                logs = self.resolve_card_face(w_card, w_face, is_deferred=True, swarm_bonus=w_s_bonus)
                self.clean_dead_enemies()
                yield {"type": "CARD", "card": w_card, "face": w_face, "logs": logs, "is_water_deferred": True}
            pending_water_effects.clear()

        # 4. Discard played cards at end of turn (except destroyed cards)
        self.active_card = None
        while self.hand.cards:
            c = self.hand.cards.pop(0)
            if c.is_destroyed:
                self.destroyed_pile.add_card(c)
            else:
                self.discard_pile.add_card(c)

    def apply_fire_spread(self, target_card: Card) -> list[str]:
        logs = []
        if Element.ICE in target_card.elements and Element.AIR in target_card.elements:
            # Fire spreading on Ice+Air card melts Ice into Water while preserving Air!
            target_card.elements.remove(Element.ICE)
            target_card.elements.add(Element.WATER)
            l_str = f"  [Fire Spread] Melted ICE into WATER on multi-element card '{target_card.top.name}'! (Now WATER + AIR)"
            logs.append(l_str)
        elif Element.ICE in target_card.elements:
            target_card.elements.remove(Element.ICE)
            target_card.elements.add(Element.WATER)
            l_str = f"  [Fire Spread] Melted ICE into WATER on '{target_card.top.name}'!"
            logs.append(l_str)
        elif Element.VINE in target_card.elements:
            target_card.elements.remove(Element.VINE)
            target_card.elements.add(Element.FIRE)
            target_card.growth_top = 0
            target_card.growth_bottom = 0
            l_str = f"  [Fire Spread] Ignited VINE into FIRE on '{target_card.top.name}'! (Growth reset to 0)"
            logs.append(l_str)
        elif Element.WATER in target_card.elements:
            target_card.is_destroyed = True
            l_str = f"  [Fire Spread] Evaporated WATER card '{target_card.top.name}'! (Card incinerated!)"
            logs.append(l_str)
        elif Element.METAL in target_card.elements:
            target_card.metal_bonus += 2
            l_str = f"  [Fire Spread] Heated METAL card '{target_card.top.name}'! (+2 Power)"
            logs.append(l_str)
        else:
            l_str = f"  [Fire Spread] Fire spread to '{target_card.top.name}', but element was unaffected."
            logs.append(l_str)
        return logs

    def resolve_enemy_intent(self, enemy: Enemy) -> list[str]:
        logs = []
        intent = enemy.current_intent
        if not intent:
            return logs

        e_desc = f"Enemy '{enemy.name}' executes intent: {intent.intent_type.name} (Atk: {intent.damage}, Def: {intent.block})"
        self._log(f"\n{e_desc}")
        logs.append(e_desc)

        if intent.intent_type == IntentType.ATTACK:
            prevented, unblocked, rem_block, rem_hp = self.player.take_damage(intent.damage)
            if prevented > 0:
                l_str = f"  -> Enemy dealt {intent.damage} dmg ({prevented} absorbed by Block, {rem_block} Block left, Player HP: {rem_hp}/{self.player.max_hp})"
            else:
                l_str = f"  -> Enemy dealt {intent.damage} dmg (0 absorbed by Block, Player HP: {self.player.hp}/{self.player.max_hp})"
            self._log(l_str)
            logs.append(l_str)
        elif intent.intent_type == IntentType.DEFEND:
            enemy.add_block(intent.block)
            l_str = f"  -> Enemy gained {intent.block} Block! Total Block: {enemy.block}"
            self._log(l_str)
            logs.append(l_str)
        elif intent.intent_type == IntentType.ATTACK_DEFEND:
            prevented, unblocked, rem_block, rem_hp = self.player.take_damage(intent.damage)
            enemy.add_block(intent.block)
            l_str = f"  -> Enemy dealt {intent.damage} dmg & gained {intent.block} Block! (Player HP: {self.player.hp}/{self.player.max_hp})"
            self._log(l_str)
            logs.append(l_str)

        enemy.advance_intent()
        return logs

    def resolve_card_face(self, card: Card, face: CardFace, is_deferred: bool = False, swarm_bonus: int = 0, custom_value: Optional[int] = None) -> list[str]:
        logs, _ = self.resolve_card_face_with_draw(card, face, is_deferred, swarm_bonus, custom_value)
        return logs

    def resolve_card_face_with_draw(self, card: Card, face: CardFace, is_deferred: bool = False, swarm_bonus: int = 0, custom_value: Optional[int] = None) -> tuple[list[str], list[Card]]:
        logs = []
        drawn_cards: list[Card] = []

        if custom_value is not None:
            effective_value = custom_value
            prefix = "Echoed Replay Face"
            face_desc = f"Playing {prefix} '{face.name}' (Scaled Echo Value: {effective_value})"
        else:
            prefix = "Deferred Water Bottom Face" if is_deferred else "Face"
            side_growth = card.get_growth(face)
            if face.effect_type in (EffectType.DAMAGE, EffectType.BLOCK):
                effective_value = face.value + side_growth + card.metal_bonus + swarm_bonus
                sw_str = f", Swarm: +{swarm_bonus}" if swarm_bonus > 0 else ""
                face_desc = f"Playing {prefix} '{face.name}' (Base: {face.value}, Side Growth: +{side_growth}, Metal: +{card.metal_bonus}{sw_str} -> Total: {effective_value})"
            else:
                effective_value = face.value
                face_desc = f"Playing {prefix} '{face.name}' (Value: {effective_value})"

        self._log(f"\n{face_desc}")
        logs.append(face_desc)
        
        targets = self.get_targets(face.target_type)
        
        for target in targets:
            if face.effect_type == EffectType.DAMAGE:
                prevented, unblocked, rem_block, rem_hp = target.take_damage(effective_value)
                if prevented > 0:
                    l_str = f"  -> Dealt {effective_value} dmg to {target.name} ({prevented} absorbed by Block, {rem_block} Block left, HP: {rem_hp}/{target.max_hp})"
                else:
                    l_str = f"  -> Dealt {effective_value} dmg to {target.name} (0 absorbed by Block, HP: {target.hp}/{target.max_hp})"
                self._log(l_str)
                logs.append(l_str)
            elif face.effect_type == EffectType.BLOCK:
                target.add_block(effective_value)
                l_str = f"  -> Added {effective_value} Block to {target.name}! Total Block: {target.block}"
                self._log(l_str)
                logs.append(l_str)
            elif face.effect_type == EffectType.HEAL:
                target.heal(effective_value)
                l_str = f"  -> Healed {target.name} for {effective_value} HP! (HP: {target.hp}/{target.max_hp})"
                self._log(l_str)
                logs.append(l_str)
            elif face.effect_type == EffectType.DRAW:
                self.player.extra_draws_next_turn += effective_value
                l_str = f"  -> Gained {effective_value} extra draws for next turn."
                self._log(l_str)
                logs.append(l_str)
            elif face.effect_type == EffectType.DRAW_INSTANT:
                for _ in range(effective_value):
                    if len(self.hand.cards) >= 10:
                        break
                    d_c = self.try_draw_card()
                    if d_c:
                        self.hand.add_card(d_c)
                        drawn_cards.append(d_c)
                l_str = f"  -> Immediately drew +{len(drawn_cards)} card(s) into current turn!"
                self._log(l_str)
                logs.append(l_str)
            elif face.effect_type == EffectType.ENERGY_NEXT_TURN:
                self.player.extra_energy_next_turn += effective_value
                l_str = f"  -> Gained +{effective_value} extra energy for next turn! (Total Next Energy: {3 + self.player.extra_energy_next_turn})"
                self._log(l_str)
                logs.append(l_str)
            elif face.effect_type == EffectType.MOVE_LOWEST_HP_TO_FRONT:
                alive_enemies = [e for e in self.enemies if e.is_alive]
                if len(alive_enemies) > 1:
                    lowest_e = min(alive_enemies, key=lambda e: e.hp)
                    self.enemies.remove(lowest_e)
                    self.enemies.insert(0, lowest_e)
                    l_str = f"  -> Repositioned lowest HP enemy '{lowest_e.name}' ({lowest_e.hp} HP) to the front!"
                else:
                    l_str = "  -> Reposition skipped: Only 1 alive enemy."
                self._log(l_str)
                logs.append(l_str)
            elif face.effect_type == EffectType.MOVE_HIGHEST_HP_TO_BACK:
                alive_enemies = [e for e in self.enemies if e.is_alive]
                if len(alive_enemies) > 1:
                    highest_e = max(alive_enemies, key=lambda e: e.hp)
                    self.enemies.remove(highest_e)
                    self.enemies.append(highest_e)
                    l_str = f"  -> Repositioned highest HP enemy '{highest_e.name}' ({highest_e.hp} HP) to the back!"
                else:
                    l_str = "  -> Reposition skipped: Only 1 alive enemy."
                self._log(l_str)
                logs.append(l_str)
            elif face.effect_type == EffectType.SWAP_FRONT_AND_BACK:
                alive_enemies = [e for e in self.enemies if e.is_alive]
                if len(alive_enemies) > 1:
                    front_e = alive_enemies[0]
                    back_e = alive_enemies[-1]
                    f_idx = self.enemies.index(front_e)
                    b_idx = self.enemies.index(back_e)
                    self.enemies[f_idx], self.enemies[b_idx] = back_e, front_e
                    l_str = f"  -> Swapped front enemy '{front_e.name}' with back enemy '{back_e.name}'!"
                else:
                    l_str = "  -> Swap skipped: Only 1 alive enemy."
                self._log(l_str)
                logs.append(l_str)

        return logs, drawn_cards

    def get_targets(self, target_type: TargetType) -> list[Any]:
        if target_type == TargetType.SELF:
            return [self.player]
        elif target_type == TargetType.CLOSEST_ENEMY:
            alive = [e for e in self.enemies if e.is_alive]
            return [alive[0]] if alive else []
        elif target_type == TargetType.LOWEST_HP_ENEMY:
            alive = [e for e in self.enemies if e.is_alive]
            return [min(alive, key=lambda e: e.hp)] if alive else []
        elif target_type == TargetType.ALL_ENEMIES:
            return [e for e in self.enemies if e.is_alive]
        return []
