from __future__ import annotations

# Colors
BG_DARK = (18, 20, 28)
PANEL_BG = (28, 32, 45)
CARD_BG_TOP = (45, 52, 75)
CARD_BG_BOTTOM = (32, 38, 55)
CARD_BORDER = (80, 90, 120)
CARD_SELECTED_BORDER = (241, 196, 15)
CARD_HOVER_BORDER = (52, 152, 219)

TEXT_WHITE = (245, 247, 250)
TEXT_MUTED = (160, 168, 190)
TEXT_GOLD = (241, 196, 15)
TEXT_GREEN = (46, 204, 113)

# Element Badge Colors
ELEMENT_COLORS = {
    "WATER": (52, 152, 219),
    "ICE": (129, 212, 250),
    "VINE": (46, 204, 113),
    "METAL": (149, 165, 166),
    "FIRE": (231, 76, 60),
    "ELECTRICITY": (241, 196, 15),
    "STONE": (127, 140, 141),
    "SWARM": (155, 89, 182),
    "ECHO": (52, 231, 228),
    "AIR": (129, 236, 236),
}

# Element Display Badges (Clean text tags that render reliably)
ELEMENT_ICONS = {
    "WATER": "WATER",
    "ICE": "ICE",
    "VINE": "VINE",
    "METAL": "METAL",
    "FIRE": "FIRE",
    "ELECTRICITY": "ELEC",
    "STONE": "STONE",
    "SWARM": "SWARM",
    "ECHO": "ECHO",
    "AIR": "AIR",
}

# Rarity Theme Colors
RARITY_COLORS = {
    "BASIC": (160, 170, 190),     # Silver Gray
    "COMMON": (46, 204, 113),    # Emerald Green
    "UNCOMMON": (241, 196, 15),  # Gold
    "RARE": (155, 89, 182)       # Amethyst Purple
}

# Layout Dimensions
WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 720

CARD_WIDTH = 140
CARD_HEIGHT = 200
CARD_CORNER_RADIUS = 8
