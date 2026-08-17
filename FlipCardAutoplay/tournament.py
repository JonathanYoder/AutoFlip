from __future__ import annotations
import copy
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict

from models import Player, Enemy, EnemyIntent, IntentType, Card
from collection import PlayerCollection, CARD_LIBRARY
from shop import CardPack

@dataclass
class TournamentTier:
    id: str
    name: str
    description: str
    entry_fee: int
    gold_reward: int
    pack_reward_count: int
    stages_enemy_lineups: List[List[Enemy]]

TOURNAMENT_TIERS: List[TournamentTier] = [
    TournamentTier(
        id="bronze_cup",
        name="Bronze Amateur Cup",
        description="Free entry tournament for beginner duelists.",
        entry_fee=0,
        gold_reward=150,
        pack_reward_count=1,
        stages_enemy_lineups=[
            # Stage 1
            [Enemy("Goblin Scout", 14, [EnemyIntent(IntentType.ATTACK, 4, 0)])],
            # Stage 2
            [
                Enemy("Goblin Guard", 18, [EnemyIntent(IntentType.ATTACK_DEFEND, 4, 4)]),
                Enemy("Goblin Scout", 14, [EnemyIntent(IntentType.ATTACK, 5, 0)])
            ],
            # Stage 3 (Final Battle)
            [
                Enemy("Goblin Captain", 24, [EnemyIntent(IntentType.ATTACK, 7, 0)]),
                Enemy("Goblin Sniper", 14, [EnemyIntent(IntentType.ATTACK, 8, 0)])
            ]
        ]
    ),
    TournamentTier(
        id="silver_trial",
        name="Silver Dungeon Trial",
        description="Challenging 3-stage dungeon with strong monsters.",
        entry_fee=50,
        gold_reward=350,
        pack_reward_count=2,
        stages_enemy_lineups=[
            # Stage 1
            [
                Enemy("Goblin Guard", 18, [EnemyIntent(IntentType.ATTACK_DEFEND, 5, 4)]),
                Enemy("Goblin Sniper", 14, [EnemyIntent(IntentType.ATTACK, 7, 0)])
            ],
            # Stage 2
            [
                Enemy("Iron Goblin", 26, [EnemyIntent(IntentType.DEFEND, 0, 8), EnemyIntent(IntentType.ATTACK, 8, 0)]),
                Enemy("Goblin Guard", 18, [EnemyIntent(IntentType.ATTACK_DEFEND, 5, 4)])
            ],
            # Stage 3 (Final Boss)
            [
                Enemy("Hobgoblin Chief", 36, [EnemyIntent(IntentType.ATTACK, 10, 0), EnemyIntent(IntentType.DEFEND, 0, 6)]),
                Enemy("Goblin Sniper", 16, [EnemyIntent(IntentType.ATTACK, 8, 0)])
            ]
        ]
    ),
    TournamentTier(
        id="gold_championship",
        name="Gold Master Championship",
        description="High-stakes tournament for master deckbuilders.",
        entry_fee=200,
        gold_reward=1000,
        pack_reward_count=4,
        stages_enemy_lineups=[
            # Stage 1
            [
                Enemy("Iron Goblin", 28, [EnemyIntent(IntentType.DEFEND, 0, 8)]),
                Enemy("Goblin Sniper", 18, [EnemyIntent(IntentType.ATTACK, 9, 0)])
            ],
            # Stage 2
            [
                Enemy("Hobgoblin Berserker", 35, [EnemyIntent(IntentType.ATTACK, 11, 0)]),
                Enemy("Goblin Guard", 22, [EnemyIntent(IntentType.ATTACK_DEFEND, 6, 6)])
            ],
            # Stage 3 (Final Boss)
            [
                Enemy("Warlord Hobgoblin", 45, [EnemyIntent(IntentType.ATTACK_DEFEND, 12, 6), EnemyIntent(IntentType.ATTACK, 14, 0)]),
                Enemy("Elite Sniper", 20, [EnemyIntent(IntentType.ATTACK, 10, 0)])
            ]
        ]
    )
]

class TournamentRun:
    def __init__(self, tier: TournamentTier, player_hp: int = 50, starting_deck_ids: Optional[List[str]] = None):
        self.tier = tier
        self.current_stage = 0  # 0, 1, 2
        self.max_stages = len(tier.stages_enemy_lineups)
        self.player_persistent_hp = player_hp
        self.current_deck_ids: List[str] = list(starting_deck_ids) if starting_deck_ids else []
        self.persistent_evergreen_growth: Dict[str, Tuple[int, int]] = {}

    def get_current_stage_enemies(self) -> List[Enemy]:
        """Returns fresh full-HP copies of enemies for the current stage!"""
        if 0 <= self.current_stage < self.max_stages:
            lineup = self.tier.stages_enemy_lineups[self.current_stage]
            return [copy.deepcopy(e) for e in lineup]
        return []

    def build_stage_deck(self) -> List[Card]:
        """Builds deck objects for current stage, preserving persistent Evergreen growth across stages!"""
        cards = []
        for cid in self.current_deck_ids:
            tmpl = CARD_LIBRARY.get(cid)
            c = tmpl.create_card() if tmpl else CARD_LIBRARY["strike_defend"].create_card()
            if cid == "ancient_evergreen" and cid in self.persistent_evergreen_growth:
                ga, gb = self.persistent_evergreen_growth[cid]
                c.face_a_growth = ga
                c.face_b_growth = gb
            cards.append(c)
        return cards

    def update_persistent_states_after_match(self, match_game):
        """Preserves Evergreen growth and deck incineration modifications for next stage!"""
        # 1. Update persistent deck IDs (reflect incinerated cards)
        rem_deck_ids = []
        active_c = [match_game.active_card] if match_game.active_card else []
        all_match_cards = match_game.draw_pile.cards + match_game.discard_pile.cards + match_game.hand.cards + active_c
        for c in all_match_cards:
            if c.template_id:
                rem_deck_ids.append(c.template_id)

        if rem_deck_ids:
            self.current_deck_ids = rem_deck_ids

        # 2. Update persistent Evergreen growth
        for c in all_match_cards + list(match_game.destroyed_pile.cards):
            if c.template_id == "ancient_evergreen":
                self.persistent_evergreen_growth["ancient_evergreen"] = (c.face_a_growth, c.face_b_growth)
                break

    def is_finished(self) -> bool:
        return self.current_stage >= self.max_stages

    def advance_stage(self, remaining_player_hp: int):
        self.player_persistent_hp = remaining_player_hp
        self.current_stage += 1

    def claim_tournament_rewards(self, collection: PlayerCollection) -> Tuple[int, int]:
        """Awards Gold and adds Unopened Booster Packs to inventory upon tournament completion!"""
        collection.gold += self.tier.gold_reward
        collection.unopened_packs_count += self.tier.pack_reward_count
        return self.tier.gold_reward, self.tier.pack_reward_count
