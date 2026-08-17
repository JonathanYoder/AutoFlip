from __future__ import annotations
import random
from typing import List, Tuple, Dict

from collection import Rarity, CardTemplate, CARD_LIBRARY, PlayerCollection, validate_deck

PACK_COST = 100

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

class CardPack:
    @staticmethod
    def open_pack() -> List[CardTemplate]:
        """Generates 5 cards per pack according to rarity probability distribution:
           - Cards 1, 2, 3: Guarantee COMMON
           - Card 4: Guarantee UNCOMMON
           - Card 5: 80% UNCOMMON, 20% RARE!
        """
        commons = [t for t in CARD_LIBRARY.values() if t.rarity == Rarity.COMMON]
        uncommons = [t for t in CARD_LIBRARY.values() if t.rarity == Rarity.UNCOMMON]
        rares = [t for t in CARD_LIBRARY.values() if t.rarity == Rarity.RARE]

        pack_cards = []
        # Slots 1-3: Commons
        for _ in range(3):
            pack_cards.append(random.choice(commons))

        # Slot 4: Uncommon
        pack_cards.append(random.choice(uncommons))

        # Slot 5: 80% Uncommon / 20% Rare
        if random.random() < 0.20 and rares:
            pack_cards.append(random.choice(rares))
        else:
            pack_cards.append(random.choice(uncommons))

        return pack_cards

class ShopManager:
    @staticmethod
    def _add_pack_cards_with_auto_sell(collection: PlayerCollection, pack_cards: List[CardTemplate]) -> int:
        auto_sell_gold = 0
        for tmpl in pack_cards:
            max_cap = get_max_owned_capacity(tmpl.rarity)
            curr_owned = collection.owned_counts.get(tmpl.id, 0)
            if curr_owned < max_cap:
                collection.owned_counts[tmpl.id] = curr_owned + 1
            else:
                # Auto-sell duplicate extra!
                collection.gold += tmpl.sell_price
                auto_sell_gold += tmpl.sell_price
        return auto_sell_gold

    @staticmethod
    def buy_pack(collection: PlayerCollection) -> Tuple[bool, str, List[CardTemplate]]:
        if collection.gold < PACK_COST:
            return False, f"Not enough Gold! Card Pack costs {PACK_COST} Gold (you have {collection.gold}g).", []

        collection.gold -= PACK_COST
        revealed_cards = CardPack.open_pack()
        auto_gold = ShopManager._add_pack_cards_with_auto_sell(collection, revealed_cards)
        collection.stats["total_packs_opened"] = collection.stats.get("total_packs_opened", 0) + 1
        collection.save_to_file()

        gold_msg = f" (Auto-sold extras for +{auto_gold}g!)" if auto_gold > 0 else ""
        return True, f"Opened Card Pack for {PACK_COST}g!{gold_msg}", revealed_cards

    @staticmethod
    def open_unopened_pack(collection: PlayerCollection) -> Tuple[bool, str, List[CardTemplate]]:
        if collection.unopened_packs_count <= 0:
            return False, "No unopened packs remaining in your inventory!", []

        collection.unopened_packs_count -= 1
        revealed_cards = CardPack.open_pack()
        auto_gold = ShopManager._add_pack_cards_with_auto_sell(collection, revealed_cards)
        collection.stats["total_packs_opened"] = collection.stats.get("total_packs_opened", 0) + 1
        collection.save_to_file()

        gold_msg = f" (Auto-sold extras for +{auto_gold}g!)" if auto_gold > 0 else ""
        return True, f"Opened Chest Booster Pack!{gold_msg}", revealed_cards

    @staticmethod
    def buy_single_card(collection: PlayerCollection, card_id: str) -> Tuple[bool, str]:
        tmpl = CARD_LIBRARY.get(card_id)
        if not tmpl:
            return False, f"Card '{card_id}' not found in Shop."
        if tmpl.rarity == Rarity.BASIC:
            return False, "Basic cards are free and unlimited!"

        max_cap = get_max_owned_capacity(tmpl.rarity)
        owned = collection.owned_counts.get(card_id, 0)
        if owned >= max_cap:
            return False, f"You already own the max allowed {max_cap} copy/copies of '{tmpl.name}'!"

        if collection.gold < tmpl.buy_price:
            return False, f"Not enough Gold! '{tmpl.name}' costs {tmpl.buy_price}g (you have {collection.gold}g)."

        collection.gold -= tmpl.buy_price
        collection.owned_counts[card_id] = collection.owned_counts.get(card_id, 0) + 1
        collection.save_to_file()
        return True, f"Bought 1x '{tmpl.name}' for {tmpl.buy_price} Gold!"

    @staticmethod
    def sell_single_card(collection: PlayerCollection, card_id: str) -> Tuple[bool, str]:
        tmpl = CARD_LIBRARY.get(card_id)
        if not tmpl:
            return False, f"Card '{card_id}' not found."
        if tmpl.rarity == Rarity.BASIC:
            return False, "Cannot sell Basic cards."

        owned = collection.owned_counts.get(card_id, 0)
        if owned <= 0:
            return False, f"You don't own any copies of '{tmpl.name}' to sell."

        collection.owned_counts[card_id] = owned - 1
        collection.gold += tmpl.sell_price
        collection.stats["total_gold_earned"] = collection.stats.get("total_gold_earned", 0) + tmpl.sell_price
        collection.save_to_file()

        # Check if active deck is affected
        is_valid, v_msg = validate_deck(collection.active_deck_ids, collection)
        warn_msg = f" Warning: Active deck is now invalid ({v_msg})." if not is_valid else ""

        return True, f"Sold 1x '{tmpl.name}' for {tmpl.sell_price} Gold!{warn_msg}"
