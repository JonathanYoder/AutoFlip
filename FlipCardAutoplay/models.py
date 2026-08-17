from __future__ import annotations
from enum import Enum, auto
from typing import Set, Optional, List

class TargetType(Enum):
    SELF = auto()
    CLOSEST_ENEMY = auto()
    LOWEST_HP_ENEMY = auto()
    ALL_ENEMIES = auto()

class EffectType(Enum):
    DAMAGE = auto()
    BLOCK = auto()
    HEAL = auto()
    DRAW = auto()
    DRAW_INSTANT = auto()
    ENERGY_NEXT_TURN = auto()
    MOVE_LOWEST_HP_TO_FRONT = auto()
    MOVE_HIGHEST_HP_TO_BACK = auto()
    SWAP_FRONT_AND_BACK = auto()

class Element(Enum):
    WATER = auto()
    ICE = auto()
    VINE = auto()
    METAL = auto()
    FIRE = auto()
    ELECTRICITY = auto()
    STONE = auto()
    SWARM = auto()
    ECHO = auto()
    AIR = auto()

class CardFace:
    def __init__(self, name: str, effect_type: EffectType, value: int, target_type: TargetType = TargetType.CLOSEST_ENEMY):
        self.name = name
        self.effect_type = effect_type
        self.value = value
        self.target_type = target_type

class Card:
    def __init__(self, top: CardFace, bottom: CardFace, elements: Optional[Set[Element]] = None, template_id: Optional[str] = None):
        self.template_id = template_id
        self.default_top = top
        self.default_bottom = bottom
        self.elements: set[Element] = elements if elements is not None else set()
        self.is_flipped = False
        self.is_destroyed = False
        self.face_a_growth = 0  # Vine growth for default_top face
        self.face_b_growth = 0  # Vine growth for default_bottom face
        self.metal_bonus = 0    # Power bonus from Fire heating Metal

    def flip(self) -> bool:
        if Element.ICE in self.elements:
            return False
        self.is_flipped = not self.is_flipped
        return True

    def get_growth(self, face: CardFace) -> int:
        if face == self.default_top:
            return self.face_a_growth
        return self.face_b_growth

    def add_growth(self, face: CardFace, amount: int):
        if face == self.default_top:
            self.face_a_growth += amount
        else:
            self.face_b_growth += amount

    def reset_growth(self):
        self.face_a_growth = 0
        self.face_b_growth = 0

    @property
    def top(self) -> CardFace:
        return self.default_bottom if self.is_flipped else self.default_top

    @property
    def bottom(self) -> CardFace:
        return self.default_top if self.is_flipped else self.default_bottom

    @property
    def active_face(self) -> CardFace:
        return self.top

class Actor:
    def __init__(self, name: str, hp: int):
        self.name = name
        self.hp = hp
        self.max_hp = hp
        self.block = 0

    def take_damage(self, amount: int) -> tuple[int, int, int, int]:
        prevented = 0
        if self.block > 0:
            if amount <= self.block:
                prevented = amount
                self.block -= amount
                unblocked = 0
            else:
                prevented = self.block
                unblocked = amount - self.block
                self.block = 0
        else:
            unblocked = amount

        self.hp = max(0, self.hp - unblocked)
        return (prevented, unblocked, self.block, self.hp)

    def add_block(self, amount: int):
        self.block += amount

    def heal(self, amount: int):
        self.hp = min(self.max_hp, self.hp + amount)

    @property
    def is_alive(self):
         return self.hp > 0

class Enemy(Actor):
    def __init__(self, name: str, hp: int, intents: Optional[List[EnemyIntent]] = None):
        super().__init__(name, hp)
        self.intents: List[EnemyIntent] = intents if intents is not None else [EnemyIntent(IntentType.ATTACK, 6, 0)]
        self.intent_index = 0

    @property
    def current_intent(self) -> EnemyIntent:
        if not self.intents:
            return EnemyIntent(IntentType.ATTACK, 6, 0)
        return self.intents[self.intent_index % len(self.intents)]

    def advance_intent(self):
        if self.intents:
            self.intent_index = (self.intent_index + 1) % len(self.intents)

class IntentType(Enum):
    ATTACK = auto()
    DEFEND = auto()
    ATTACK_DEFEND = auto()

class EnemyIntent:
    def __init__(self, intent_type: IntentType, damage: int = 0, block: int = 0):
        self.intent_type = intent_type
        self.damage = damage
        self.block = block

    def get_summary(self) -> str:
        if self.intent_type == IntentType.ATTACK:
            return f"Attack ({self.damage})"
        elif self.intent_type == IntentType.DEFEND:
            return f"Defend ({self.block})"
        elif self.intent_type == IntentType.ATTACK_DEFEND:
            return f"Atk ({self.damage}) + Def ({self.block})"
        return "Unknown"

class Player(Actor):
    def __init__(self, name: str, hp: int, starting_energy: int = 3):
        super().__init__(name, hp)
        self.energy = starting_energy
        self.draw_amount = 5
        self.extra_draws_next_turn = 0
        self.extra_energy_next_turn = 0
