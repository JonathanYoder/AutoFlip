from __future__ import annotations
import json
import os
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Tuple, Any

from models import Element, Card
from templates import CardFactory, PREDEFINED_FACES

TARGET_DECK_SIZE = 15
SAVE_FILEPATH = "save_data.json"

class Rarity(Enum):
    BASIC = auto()
    COMMON = auto()
    UNCOMMON = auto()
    RARE = auto()

@dataclass
class CardTemplate:
    id: str
    name: str
    top_type: str
    bottom_type: str
    elements: Set[Element]
    rarity: Rarity
    buy_price: int
    sell_price: int

    def create_card(self) -> Card:
        return CardFactory.create_card(self.top_type, self.bottom_type, elements=set(self.elements), template_id=self.id)

# Full Card Catalog Definition (Expanded with Air, Draw, Energy, Shifter & Multi-Element Cards)
CARD_LIBRARY: Dict[str, CardTemplate] = {
    # Basic Cards (Free & Unlimited)
    "strike_defend": CardTemplate(
        id="strike_defend",
        name="Strike / Defend",
        top_type="strike",
        bottom_type="defend",
        elements=set(),
        rarity=Rarity.BASIC,
        buy_price=0,
        sell_price=0
    ),
    "defend_strike": CardTemplate(
        id="defend_strike",
        name="Defend / Strike",
        top_type="defend",
        bottom_type="strike",
        elements=set(),
        rarity=Rarity.BASIC,
        buy_price=0,
        sell_price=0
    ),

    # Common Cards (Max 3 per deck, Buy: 50g, Sell: 25g)
    "defend_sweep": CardTemplate(
        id="defend_sweep",
        name="Vine Shield / Sweep",
        top_type="defend",
        bottom_type="sweep",
        elements={Element.VINE},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "vine_lash": CardTemplate(
        id="vine_lash",
        name="Vine Lash / Defend",
        top_type="vine_lash",
        bottom_type="defend",
        elements={Element.VINE},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "defend_strike_water": CardTemplate(
        id="defend_strike_water",
        name="Water Shield / Strike",
        top_type="defend",
        bottom_type="strike",
        elements={Element.WATER},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "ice_defend_strike": CardTemplate(
        id="ice_defend_strike",
        name="Ice Shield / Strike",
        top_type="defend",
        bottom_type="strike",
        elements={Element.ICE},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "metal_strike_defend": CardTemplate(
        id="metal_strike_defend",
        name="Iron Strike / Defend",
        top_type="strike",
        bottom_type="defend",
        elements={Element.METAL},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "fire_flame_sweep": CardTemplate(
        id="fire_flame_sweep",
        name="Flame Sweep / Snipe",
        top_type="flame_sweep",
        bottom_type="snipe",
        elements={Element.FIRE},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "zap_strike": CardTemplate(
        id="zap_strike",
        name="Zap / Strike",
        top_type="zap",
        bottom_type="strike",
        elements={Element.ELECTRICITY},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "swarm_strike_defend": CardTemplate(
        id="swarm_strike_defend",
        name="Swarm Strike / Defend",
        top_type="swarm_strike",
        bottom_type="swarm_defend",
        elements={Element.SWARM},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "air_breeze": CardTemplate(
        id="air_breeze",
        name="Air Gust / Breeze",
        top_type="gust",
        bottom_type="breeze",
        elements={Element.AIR},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "gale_force": CardTemplate(
        id="gale_force",
        name="Gale Strike / Defend",
        top_type="gale_strike",
        bottom_type="defend",
        elements={Element.AIR},
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),
    "sweep_snipe": CardTemplate(
        id="sweep_snipe",
        name="Sweep / Snipe",
        top_type="sweep",
        bottom_type="snipe",
        elements=set(),
        rarity=Rarity.COMMON,
        buy_price=50,
        sell_price=25
    ),

    # Uncommon Cards (Max 2 per deck, Buy: 150g, Sell: 75g)
    "vine_growth_strike": CardTemplate(
        id="vine_growth_strike",
        name="Vine Strike / Snipe",
        top_type="strike",
        bottom_type="snipe",
        elements={Element.VINE},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "water_tidal_sweep": CardTemplate(
        id="water_tidal_sweep",
        name="Tidal Strike / Sweep",
        top_type="tidal_strike",
        bottom_type="sweep",
        elements={Element.WATER},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "ice_glacial_snipe": CardTemplate(
        id="ice_glacial_snipe",
        name="Glacial Strike / Snipe",
        top_type="glacial_strike",
        bottom_type="snipe",
        elements={Element.ICE},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "metal_panic": CardTemplate(
        id="metal_panic",
        name="Metal Strike / Panic Defend",
        top_type="strike",
        bottom_type="panic_defend",
        elements={Element.METAL},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "metal_iron_cut": CardTemplate(
        id="metal_iron_cut",
        name="Iron Cut / Fortress",
        top_type="iron_cut",
        bottom_type="fortress",
        elements={Element.METAL},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "spark_jolt": CardTemplate(
        id="spark_jolt",
        name="Spark / Jolt Defend",
        top_type="spark",
        bottom_type="jolt_defend",
        elements={Element.ELECTRICITY},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "thunder_zap_defend": CardTemplate(
        id="thunder_zap_defend",
        name="Zap Sweep / Defend",
        top_type="zap",
        bottom_type="defend",
        elements={Element.ELECTRICITY},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "fire_strike_defend": CardTemplate(
        id="fire_strike_defend",
        name="Fire Strike / Defend",
        top_type="strike",
        bottom_type="defend",
        elements={Element.FIRE},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "fire_blaze_panic": CardTemplate(
        id="fire_blaze_panic",
        name="Blaze Strike / Panic Defend",
        top_type="blaze_strike",
        bottom_type="panic_defend",
        elements={Element.FIRE},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "granite_guard_boulder": CardTemplate(
        id="granite_guard_boulder",
        name="Granite Guard / Boulder",
        top_type="granite_guard",
        bottom_type="boulder",
        elements={Element.STONE},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "swarm_sweep_snipe": CardTemplate(
        id="swarm_sweep_snipe",
        name="Swarm Sweep / Snipe",
        top_type="swarm_strike",
        bottom_type="snipe",
        elements={Element.SWARM},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "swarm_call": CardTemplate(
        id="swarm_call",
        name="Swarm Rally / Surge",
        top_type="swarm_rally",
        bottom_type="swarm_surge",
        elements={Element.SWARM},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "wind_gasp": CardTemplate(
        id="wind_gasp",
        name="Wind Swap / Strike",
        top_type="wind_swap",
        bottom_type="strike",
        elements={Element.AIR},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),
    "echo_pulse_snipe": CardTemplate(
        id="echo_pulse_snipe",
        name="Echo Strike / Snipe",
        top_type="echo_strike",
        bottom_type="snipe",
        elements={Element.ECHO},
        rarity=Rarity.UNCOMMON,
        buy_price=150,
        sell_price=75
    ),

    # Rare Cards (Max 1 per deck, Buy: 500g, Sell: 250g)
    "boulder_fortress": CardTemplate(
        id="boulder_fortress",
        name="Boulder Smash / Fortress",
        top_type="boulder",
        bottom_type="fortress",
        elements={Element.STONE},
        rarity=Rarity.RARE,
        buy_price=500,
        sell_price=250
    ),
    "echo_strike_defend": CardTemplate(
        id="echo_strike_defend",
        name="Echo Strike / Echo Defend",
        top_type="echo_strike",
        bottom_type="echo_defend",
        elements={Element.ECHO},
        rarity=Rarity.RARE,
        buy_price=500,
        sell_price=250
    ),
    "ancient_evergreen": CardTemplate(
        id="ancient_evergreen",
        name="Ancient Evergreen",
        top_type="evergreen_strike",
        bottom_type="evergreen_guard",
        elements={Element.VINE},
        rarity=Rarity.RARE,
        buy_price=500,
        sell_price=250
    ),
    "inferno_purge": CardTemplate(
        id="inferno_purge",
        name="Inferno Purge",
        top_type="inferno_flare",
        bottom_type="purge_strike",
        elements={Element.FIRE},
        rarity=Rarity.RARE,
        buy_price=500,
        sell_price=250
    ),
    "verdant_spring": CardTemplate(
        id="verdant_spring",
        name="Verdant Spring",
        top_type="spring_shield",
        bottom_type="spring_lash",
        elements={Element.VINE, Element.WATER},
        rarity=Rarity.RARE,
        buy_price=500,
        sell_price=250
    ),
    "tempest_hive": CardTemplate(
        id="tempest_hive",
        name="Tempest Hive",
        top_type="hive_jolt",
        bottom_type="hive_echo",
        elements={Element.ELECTRICITY, Element.ECHO, Element.SWARM},
        rarity=Rarity.RARE,
        buy_price=500,
        sell_price=250
    ),
    "frost_zephyr": CardTemplate(
        id="frost_zephyr",
        name="Frost Zephyr",
        top_type="frost_gust",
        bottom_type="zephyr_shield",
        elements={Element.ICE, Element.AIR},
        rarity=Rarity.RARE,
        buy_price=500,
        sell_price=250
    ),
}

@dataclass
class PlayerCollection:
    gold: int = 250
    unopened_packs_count: int = 1
    # Map card_id -> total owned copies count
    owned_counts: Dict[str, int] = field(default_factory=dict)
    # Active 15-card deck list of card_ids
    active_deck_ids: List[str] = field(default_factory=list)
    # Named saved decks: deck_name -> list of 15 card_ids
    saved_decks: Dict[str, List[str]] = field(default_factory=dict)
    # Tournament Career Statistics
    stats: Dict[str, Any] = field(default_factory=lambda: {
        "tournaments_entered": 0,
        "tournaments_won": 0,
        "tournaments_lost": 0,
        "stages_cleared": 0,
        "total_gold_earned": 0,
        "total_packs_opened": 0,
        "tier_records": {}
    })

    def __post_init__(self):
        # Guarantee every card in CARD_LIBRARY is present in owned_counts!
        for cid, tmpl in CARD_LIBRARY.items():
            if cid not in self.owned_counts:
                if tmpl.rarity == Rarity.BASIC:
                    self.owned_counts[cid] = 999
                elif tmpl.rarity == Rarity.COMMON:
                    self.owned_counts[cid] = 3
                elif tmpl.rarity == Rarity.UNCOMMON:
                    self.owned_counts[cid] = 2
                elif tmpl.rarity == Rarity.RARE:
                    self.owned_counts[cid] = 1

        if not self.active_deck_ids:
            # Starter 15 Deck Template
            self.active_deck_ids = [
                "strike_defend", "strike_defend", "strike_defend", "strike_defend",
                "defend_strike", "defend_strike", "defend_strike",
                "defend_sweep", "vine_lash", "defend_strike_water",
                "ice_defend_strike", "metal_strike_defend", "fire_flame_sweep",
                "zap_strike", "air_breeze"
            ]

        if not self.saved_decks:
            self.saved_decks["Starter 15 Deck"] = list(self.active_deck_ids)

        if not self.stats:
            self.stats = {
                "tournaments_entered": 0,
                "tournaments_won": 0,
                "tournaments_lost": 0,
                "stages_cleared": 0,
                "total_gold_earned": 0,
                "total_packs_opened": 0,
                "tier_records": {}
            }

    def save_to_file(self, filepath: str = SAVE_FILEPATH):
        """Saves player gold, collection, decks, and tournament stats to JSON file!"""
        data = {
            "gold": self.gold,
            "unopened_packs_count": self.unopened_packs_count,
            "owned_counts": self.owned_counts,
            "active_deck_ids": self.active_deck_ids,
            "saved_decks": self.saved_decks,
            "stats": self.stats,
        }
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving to JSON file '{filepath}': {e}")

    @classmethod
    def load_from_file(cls, filepath: str = SAVE_FILEPATH) -> PlayerCollection:
        """Loads persistent collection, decks, and stats from JSON file (or creates default if missing)!"""
        if not os.path.exists(filepath):
            col = cls()
            col.save_to_file(filepath)
            return col

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            gold = data.get("gold", 250)
            unopened_packs_count = data.get("unopened_packs_count", 1)
            owned_counts = data.get("owned_counts", {})
            active_deck_ids = data.get("active_deck_ids", [])
            saved_decks = data.get("saved_decks", {})
            stats = data.get("stats", {})

            col = cls(
                gold=gold,
                unopened_packs_count=unopened_packs_count,
                owned_counts=owned_counts,
                active_deck_ids=active_deck_ids,
                saved_decks=saved_decks,
                stats=stats
            )
            return col
        except Exception as e:
            print(f"Error loading save file '{filepath}': {e}. Loading default collection.")
            col = cls()
            return col

    def record_tournament_entry(self, tier_id: str):
        self.stats["tournaments_entered"] = self.stats.get("tournaments_entered", 0) + 1
        t_records = self.stats.setdefault("tier_records", {})
        rec = t_records.setdefault(tier_id, {"entered": 0, "wins": 0, "losses": 0})
        rec["entered"] += 1
        self.save_to_file()

    def record_stage_cleared(self):
        self.stats["stages_cleared"] = self.stats.get("stages_cleared", 0) + 1
        self.save_to_file()

    def record_tournament_win(self, tier_id: str, gold_reward: int, packs_reward: int):
        self.stats["tournaments_won"] = self.stats.get("tournaments_won", 0) + 1
        self.stats["total_gold_earned"] = self.stats.get("total_gold_earned", 0) + gold_reward
        t_records = self.stats.setdefault("tier_records", {})
        rec = t_records.setdefault(tier_id, {"entered": 0, "wins": 0, "losses": 0})
        rec["wins"] += 1
        self.save_to_file()

    def record_tournament_loss(self, tier_id: str):
        self.stats["tournaments_lost"] = self.stats.get("tournaments_lost", 0) + 1
        t_records = self.stats.setdefault("tier_records", {})
        rec = t_records.setdefault(tier_id, {"entered": 0, "wins": 0, "losses": 0})
        rec["losses"] += 1
        self.save_to_file()

    def build_deck_objects(self, deck_ids: Optional[List[str]] = None) -> List[Card]:
        ids_to_use = deck_ids if deck_ids is not None else self.active_deck_ids
        cards = []
        for cid in ids_to_use:
            tmpl = CARD_LIBRARY.get(cid)
            if tmpl:
                cards.append(tmpl.create_card())
            else:
                cards.append(CARD_LIBRARY["strike_defend"].create_card())
        return cards

    def save_deck(self, name: str, deck_ids: List[str]) -> Tuple[bool, str]:
        valid, msg = validate_deck(deck_ids, self)
        if not valid:
            return False, f"Cannot save deck '{name}': {msg}"
        self.saved_decks[name] = list(deck_ids)
        self.save_to_file()
        return True, f"Saved deck '{name}' successfully!"

def get_max_owned_capacity(rarity: Rarity) -> int:
    if rarity == Rarity.BASIC:
        return 999
    elif rarity == Rarity.COMMON:
        return 3
    elif rarity == Rarity.UNCOMMON:
        return 2
    elif rarity == Rarity.RARE:
        return 1
    return 999

def validate_deck(deck_ids: List[str], collection: PlayerCollection) -> Tuple[bool, str]:
    if len(deck_ids) != TARGET_DECK_SIZE:
        return False, f"Deck must contain exactly {TARGET_DECK_SIZE} cards (currently has {len(deck_ids)})."

    counts: Dict[str, int] = {}
    for cid in deck_ids:
        counts[cid] = counts.get(cid, 0) + 1

    for cid, qty in counts.items():
        tmpl = CARD_LIBRARY.get(cid)
        if not tmpl:
            return False, f"Unknown card ID '{cid}' in deck."

        owned = collection.owned_counts.get(cid, 0)
        if tmpl.rarity != Rarity.BASIC and qty > owned:
            return False, f"Deck contains {qty} copies of '{tmpl.name}', but you only own {owned}."

        if tmpl.rarity == Rarity.COMMON and qty > 3:
            return False, f"Cannot include more than 3 copies of Common card '{tmpl.name}'."
        elif tmpl.rarity == Rarity.UNCOMMON and qty > 2:
            return False, f"Cannot include more than 2 copies of Uncommon card '{tmpl.name}'."
        elif tmpl.rarity == Rarity.RARE and qty > 1:
            return False, f"Cannot include more than 1 copy of Rare card '{tmpl.name}'."

    return True, "Deck is valid!"
