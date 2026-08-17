from __future__ import annotations
from typing import Set, Optional
from models import CardFace, EffectType, TargetType, Card, Element

# Predefined faces
STRIKE_FACE = CardFace("Strike", EffectType.DAMAGE, 6, TargetType.CLOSEST_ENEMY)
DEFEND_FACE = CardFace("Defend", EffectType.BLOCK, 5, TargetType.SELF)
SNIPE_FACE = CardFace("Snipe", EffectType.DAMAGE, 10, TargetType.LOWEST_HP_ENEMY)
SWEEP_FACE = CardFace("Sweep", EffectType.DAMAGE, 4, TargetType.ALL_ENEMIES)
PANIC_DEFEND_FACE = CardFace("Panic Defend", EffectType.BLOCK, 10, TargetType.SELF)

# Electricity Templates (lower base stats, free action)
SPARK_FACE = CardFace("Spark", EffectType.DAMAGE, 4, TargetType.CLOSEST_ENEMY)
ZAP_FACE = CardFace("Zap", EffectType.DAMAGE, 3, TargetType.ALL_ENEMIES)
JOLT_DEFEND_FACE = CardFace("Jolt Defend", EffectType.BLOCK, 3, TargetType.SELF)

# Stone Templates (heavy stats, 2 enemy actions)
BOULDER_FACE = CardFace("Boulder", EffectType.DAMAGE, 15, TargetType.CLOSEST_ENEMY)
FORTRESS_FACE = CardFace("Fortress", EffectType.BLOCK, 12, TargetType.SELF)
GRANITE_GUARD_FACE = CardFace("Granite Guard", EffectType.BLOCK, 14, TargetType.SELF)

# Swarm Templates (scales with contiguous Swarm group size)
SWARM_STRIKE_FACE = CardFace("Swarm Strike", EffectType.DAMAGE, 6, TargetType.CLOSEST_ENEMY)
SWARM_DEFEND_FACE = CardFace("Swarm Defend", EffectType.BLOCK, 5, TargetType.SELF)
SWARM_RALLY_FACE = CardFace("Swarm Rally", EffectType.DRAW_INSTANT, 2, TargetType.SELF)
SWARM_SURGE_FACE = CardFace("Swarm Surge", EffectType.DRAW, 2, TargetType.SELF)

# Echo Templates (low base stats, replays previous card at 1/3 power rounded up)
ECHO_STRIKE_FACE = CardFace("Echo Strike", EffectType.DAMAGE, 2, TargetType.CLOSEST_ENEMY)
ECHO_DEFEND_FACE = CardFace("Echo Defend", EffectType.BLOCK, 1, TargetType.SELF)

# Elemental Expansion Faces (Ice, Water, Vine, Fire, Metal, Air)
GLACIAL_STRIKE_FACE = CardFace("Glacial Strike", EffectType.DAMAGE, 7, TargetType.CLOSEST_ENEMY)
ICE_SHIELD_FACE = CardFace("Ice Shield", EffectType.BLOCK, 7, TargetType.SELF)
VINE_LASH_FACE = CardFace("Vine Lash", EffectType.DAMAGE, 6, TargetType.CLOSEST_ENEMY)
TIDAL_STRIKE_FACE = CardFace("Tidal Strike", EffectType.DAMAGE, 7, TargetType.CLOSEST_ENEMY)
FLAME_SWEEP_FACE = CardFace("Flame Sweep", EffectType.DAMAGE, 5, TargetType.ALL_ENEMIES)
BLAZE_STRIKE_FACE = CardFace("Blaze Strike", EffectType.DAMAGE, 8, TargetType.CLOSEST_ENEMY)
IRON_CUT_FACE = CardFace("Iron Cut", EffectType.DAMAGE, 8, TargetType.CLOSEST_ENEMY)

# Air & New Mechanics Faces
GUST_FACE = CardFace("Gust", EffectType.DRAW_INSTANT, 1, TargetType.SELF)
BREEZE_FACE = CardFace("Breeze", EffectType.ENERGY_NEXT_TURN, 1, TargetType.SELF)
GALE_STRIKE_FACE = CardFace("Gale Strike", EffectType.MOVE_LOWEST_HP_TO_FRONT, 5, TargetType.CLOSEST_ENEMY)
WIND_SWAP_FACE = CardFace("Wind Swap", EffectType.SWAP_FRONT_AND_BACK, 4, TargetType.CLOSEST_ENEMY)

# Tournament Persistent & Dual Element Faces
EVERGREEN_STRIKE_FACE = CardFace("Evergreen Strike", EffectType.DAMAGE, 8, TargetType.CLOSEST_ENEMY)
EVERGREEN_GUARD_FACE = CardFace("Evergreen Guard", EffectType.BLOCK, 8, TargetType.SELF)
INFERNO_FLARE_FACE = CardFace("Inferno Flare", EffectType.DAMAGE, 12, TargetType.ALL_ENEMIES)
PURGE_STRIKE_FACE = CardFace("Purge Strike", EffectType.DAMAGE, 14, TargetType.CLOSEST_ENEMY)
SPRING_SHIELD_FACE = CardFace("Spring Shield", EffectType.BLOCK, 8, TargetType.SELF)
SPRING_LASH_FACE = CardFace("Spring Lash", EffectType.DAMAGE, 8, TargetType.CLOSEST_ENEMY)
HIVE_JOLT_FACE = CardFace("Hive Jolt", EffectType.DAMAGE, 2, TargetType.ALL_ENEMIES)
HIVE_ECHO_FACE = CardFace("Hive Echo", EffectType.BLOCK, 2, TargetType.SELF)
FROST_GUST_FACE = CardFace("Frost Gust", EffectType.MOVE_HIGHEST_HP_TO_BACK, 6, TargetType.CLOSEST_ENEMY)
ZEPHYR_SHIELD_FACE = CardFace("Zephyr Shield", EffectType.BLOCK, 7, TargetType.SELF)

PREDEFINED_FACES = {
    "strike": STRIKE_FACE,
    "defend": DEFEND_FACE,
    "snipe": SNIPE_FACE,
    "sweep": SWEEP_FACE,
    "panic_defend": PANIC_DEFEND_FACE,
    "spark": SPARK_FACE,
    "zap": ZAP_FACE,
    "jolt_defend": JOLT_DEFEND_FACE,
    "boulder": BOULDER_FACE,
    "fortress": FORTRESS_FACE,
    "granite_guard": GRANITE_GUARD_FACE,
    "swarm_strike": SWARM_STRIKE_FACE,
    "swarm_defend": SWARM_DEFEND_FACE,
    "swarm_rally": SWARM_RALLY_FACE,
    "swarm_surge": SWARM_SURGE_FACE,
    "echo_strike": ECHO_STRIKE_FACE,
    "echo_defend": ECHO_DEFEND_FACE,
    "glacial_strike": GLACIAL_STRIKE_FACE,
    "ice_shield": ICE_SHIELD_FACE,
    "vine_lash": VINE_LASH_FACE,
    "tidal_strike": TIDAL_STRIKE_FACE,
    "flame_sweep": FLAME_SWEEP_FACE,
    "blaze_strike": BLAZE_STRIKE_FACE,
    "iron_cut": IRON_CUT_FACE,
    "gust": GUST_FACE,
    "breeze": BREEZE_FACE,
    "gale_strike": GALE_STRIKE_FACE,
    "wind_swap": WIND_SWAP_FACE,
    "evergreen_strike": EVERGREEN_STRIKE_FACE,
    "evergreen_guard": EVERGREEN_GUARD_FACE,
    "inferno_flare": INFERNO_FLARE_FACE,
    "purge_strike": PURGE_STRIKE_FACE,
    "spring_shield": SPRING_SHIELD_FACE,
    "spring_lash": SPRING_LASH_FACE,
    "hive_jolt": HIVE_JOLT_FACE,
    "hive_echo": HIVE_ECHO_FACE,
    "frost_gust": FROST_GUST_FACE,
    "zephyr_shield": ZEPHYR_SHIELD_FACE
}

class CardFactory:
    @staticmethod
    def create_card(top_type: str, bottom_type: str, elements: Optional[Set[Element]] = None, template_id: Optional[str] = None) -> Card:
        top = PREDEFINED_FACES.get(top_type.lower())
        bottom = PREDEFINED_FACES.get(bottom_type.lower())
        
        if top and bottom:
            top_clone = CardFace(top.name, top.effect_type, top.value, top.target_type)
            bot_clone = CardFace(bottom.name, bottom.effect_type, bottom.value, bottom.target_type)
            return Card(top_clone, bot_clone, elements=elements, template_id=template_id)
            
        raise ValueError(f"Unknown face types: {top_type}, {bottom_type}")
