from __future__ import annotations
import random
from typing import List, Optional
from models import Card

class Zone:
    def __init__(self):
        self.cards: List[Card] = []

    def add_card(self, card: Card):
        self.cards.append(card)

class DrawPile(Zone):
    def draw(self) -> Optional[Card]:
         if self.cards:
             return self.cards.pop()
         return None

    def peek_top_card(self) -> Optional[Card]:
         if self.cards:
              return self.cards[-1]
         return None

    def shuffle_in(self, new_cards: List[Card]):
         self.cards.extend(new_cards)
         random.shuffle(self.cards)

class DiscardPile(Zone):
     pass

class DestroyedPile(Zone):
     pass

class Hand(Zone):
     def __init__(self, max_size=10):
         super().__init__()
         self.max_size = max_size

     def remove_card(self, index: int) -> Optional[Card]:
         if 0 <= index < len(self.cards):
             return self.cards.pop(index)
         return None

     def flip_card(self, index: int):
         if 0 <= index < len(self.cards):
             self.cards[index].flip()

     def rearrange(self, old_index: int, new_index: int):
         if 0 <= old_index < len(self.cards) and 0 <= new_index < len(self.cards):
              card = self.cards.pop(old_index)
              self.cards.insert(new_index, card)
