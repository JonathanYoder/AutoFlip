from __future__ import annotations
import sys
import time
import math
import pygame
from typing import List, Optional, Tuple, Dict, Set

from models import Player, Enemy, Element, Card, CardFace, EffectType, TargetType
from engine import Game
from templates import CardFactory, PREDEFINED_FACES
from collection import PlayerCollection, CARD_LIBRARY, CardTemplate, Rarity, validate_deck, TARGET_DECK_SIZE
from shop import ShopManager, PACK_COST, CardPack, get_max_owned_capacity
from tournament import TOURNAMENT_TIERS, TournamentTier, TournamentRun
from ui.theme import (
    WINDOW_WIDTH, WINDOW_HEIGHT, BG_DARK, PANEL_BG,
    TEXT_WHITE, TEXT_MUTED, TEXT_GOLD, TEXT_GREEN, CARD_WIDTH, CARD_HEIGHT,
    RARITY_COLORS, ELEMENT_COLORS, ELEMENT_ICONS
)
from ui.card_widget import CardWidget

class Button:
    def __init__(self, rect: pygame.Rect, text: str, bg_color: tuple, text_color: tuple = TEXT_WHITE):
        self.rect = rect
        self.text = text
        self.bg_color = bg_color
        self.text_color = text_color
        self.is_hovered = False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, enabled: bool = True):
        color = self.bg_color if enabled else (50, 55, 70)
        if enabled and self.is_hovered:
            color = (min(255, color[0] + 30), min(255, color[1] + 30), min(255, color[2] + 30))

        pygame.draw.rect(surface, color, self.rect, border_radius=6)
        pygame.draw.rect(surface, (100, 110, 140), self.rect, 2, border_radius=6)

        txt_col = self.text_color if enabled else (120, 125, 140)
        txt = font.render(self.text, True, txt_col)
        surface.blit(txt, (self.rect.x + (self.rect.width - txt.get_width()) // 2,
                           self.rect.y + (self.rect.height - txt.get_height()) // 2))

def get_face_description_text(face: CardFace) -> str:
    if face.effect_type == EffectType.DAMAGE:
        if face.target_type == TargetType.ALL_ENEMIES:
            return f"Deals {face.value} Damage to ALL enemies."
        elif face.target_type == TargetType.LOWEST_HP_ENEMY:
            return f"Deals {face.value} Damage to enemy with LOWEST HP."
        return f"Deals {face.value} Damage to closest enemy."
    elif face.effect_type == EffectType.BLOCK:
        return f"Grants +{face.value} Block shield to Hero."
    elif face.effect_type == EffectType.HEAL:
        return f"Restores +{face.value} HP to Hero."
    elif face.effect_type == EffectType.DRAW:
        return f"Grants +{face.value} extra card draw(s) for the NEXT turn."
    elif face.effect_type == EffectType.DRAW_INSTANT:
        return f"Immediately draws +{face.value} card(s) into current turn!"
    elif face.effect_type == EffectType.ENERGY_NEXT_TURN:
        return f"Grants +{face.value} extra energy for the NEXT turn."
    elif face.effect_type == EffectType.MOVE_LOWEST_HP_TO_FRONT:
        return f"Moves lowest-HP enemy to FRONT (+4 bonus dmg if 1 enemy)."
    elif face.effect_type == EffectType.MOVE_HIGHEST_HP_TO_BACK:
        return f"Moves highest-HP enemy to BACK (+4 bonus block if 1 enemy)."
    elif face.effect_type == EffectType.SWAP_FRONT_AND_BACK:
        return f"Swaps FRONT and BACK enemies (+4 bonus dmg if 1 enemy)."
    return f"{face.effect_type.name}: {face.value}"

def get_element_passive_notes(elements: Set[Element]) -> str:
    notes = []
    for elem in elements:
        if elem == Element.AIR:
            notes.append("Air: Costs 0 Energy to flip/move. Fans Fire (+2).")
        elif elem == Element.VINE:
            notes.append("Vine: Gains +2 permanent growth per play. Scorched by Fire.")
        elif elem == Element.WATER:
            notes.append("Water: Defers bottom face to water Vine cards (+2 Growth).")
        elif elem == Element.ICE:
            notes.append("Ice: Costs 0 Energy to move! Locked face (cannot flip unless melted into Water by Fire).")
        elif elem == Element.FIRE:
            notes.append("Fire: Empowers Fire (+1), heats Metal (+3), ignites Vine, melts Ice.")
        elif elem == Element.ELECTRICITY:
            notes.append("Elec: Free action. Conducts through Metal (+5).")
        elif elem == Element.STONE:
            notes.append("Stone: Heavy stats. Takes 2 enemy actions.")
        elif elem == Element.SWARM:
            notes.append("Swarm: Scales power based on contiguous Swarm group size.")
        elif elem == Element.ECHO:
            notes.append("Echo: Replays previous card face at 1/3 power rounded up.")
        elif elem == Element.METAL:
            notes.append("Metal: Heated by Fire (+3) and conducted by Electricity (+5).")
    return "  |  ".join(notes) if notes else "Basic Card: Standard flip and move rules."

def compute_hand_swarm_bonuses(cards: List[Card]) -> Tuple[Dict[Card, int], Dict[Card, int]]:
    swarm_bonuses = {}
    swarm_groups = {}
    curr_group = []
    for c in cards:
        if Element.SWARM in c.elements:
            curr_group.append(c)
        else:
            if curr_group:
                b_val = 2 * (len(curr_group) - 1)
                g_size = len(curr_group)
                for gc in curr_group:
                    swarm_bonuses[gc] = b_val
                    swarm_groups[gc] = g_size
                curr_group = []
    if curr_group:
        b_val = 2 * (len(curr_group) - 1)
        g_size = len(curr_group)
        for gc in curr_group:
            swarm_bonuses[gc] = b_val
            swarm_groups[gc] = g_size
    return swarm_bonuses, swarm_groups

def compute_hand_elemental_previews(cards: List[Card]) -> Dict[Card, dict]:
    """Calculates exact real-time interaction previews for all cards in current hand order!"""
    previews = {c: {"tag": None, "color": None, "elec_bonus": 0, "fire_bonus": 0, "water_growth": 0} for c in cards}

    if not cards:
        return previews

    for i, card in enumerate(cards):
        # 1. Water Interactions Left-to-Right
        if Element.WATER in card.elements:
            if i + 1 < len(cards):
                next_c = cards[i + 1]
                if Element.VINE in next_c.elements:
                    previews[card]["tag"] = "Water (Sec) -> Waters Vine (+2)"
                    previews[card]["color"] = (52, 152, 219)
                    previews[next_c]["water_growth"] += 2
                    previews[next_c]["tag"] = "+2 Growth (Sec Water)"
                    previews[next_c]["color"] = (46, 204, 113)

        # 2. Air Interactions Left-to-Right (Fans Fire +2)
        elif Element.AIR in card.elements:
            if i + 1 < len(cards):
                next_c = cards[i + 1]
                if Element.FIRE in next_c.elements:
                    previews[card]["tag"] = "Air -> Fans Fire (+2)"
                    previews[card]["color"] = (129, 236, 236)
                    previews[next_c]["fire_bonus"] += 2
                    previews[next_c]["tag"] = "+2 Power (from Air)"
                    previews[next_c]["color"] = (129, 236, 236)

        # 3. Fire Interactions Left-to-Right
        elif Element.FIRE in card.elements:
            if i + 1 < len(cards):
                next_c = cards[i + 1]
                if Element.ICE in next_c.elements:
                    previews[card]["tag"] = "Fire -> Melts Ice"
                    previews[card]["color"] = (231, 76, 60)
                    previews[next_c]["tag"] = "Melts -> WATER Card"
                    previews[next_c]["color"] = (52, 152, 219)
                elif Element.VINE in next_c.elements:
                    total_growth = next_c.face_a_growth + next_c.face_b_growth
                    if total_growth > 0:
                        previews[card]["tag"] = "Fire -> Scorches Vine"
                        previews[card]["color"] = (231, 76, 60)
                        previews[next_c]["tag"] = "Scorched! Growth->0"
                        previews[next_c]["color"] = (192, 57, 43)
                    else:
                        previews[card]["tag"] = "Fire -> Ignites Vine"
                        previews[card]["color"] = (231, 76, 60)
                        previews[next_c]["tag"] = "Ignites -> FIRE Card"
                        previews[next_c]["color"] = (231, 76, 60)
                elif Element.WATER in next_c.elements:
                    previews[card]["tag"] = "Fire -> Evaporates Water"
                    previews[card]["color"] = (231, 76, 60)
                    previews[next_c]["tag"] = "Evaporates Water"
                    previews[next_c]["color"] = (192, 57, 43)
                elif Element.METAL in next_c.elements:
                    previews[card]["tag"] = "Fire -> Heats Metal (+3)"
                    previews[card]["color"] = (231, 76, 60)
                    previews[next_c]["fire_bonus"] += 3
                    previews[next_c]["tag"] = "+3 Metal (from Fire)"
                    previews[next_c]["color"] = (230, 126, 34)
                elif Element.FIRE in next_c.elements:
                    previews[card]["tag"] = "Fire -> Heat Fire (+1)"
                    previews[card]["color"] = (231, 76, 60)
                    previews[next_c]["fire_bonus"] += 1
                    previews[next_c]["tag"] = "+1 Heat (from Fire)"
                    previews[next_c]["color"] = (230, 126, 34)
                elif Element.AIR in next_c.elements or Element.ELECTRICITY in next_c.elements or Element.STONE in next_c.elements or Element.ECHO in next_c.elements:
                    previews[card]["tag"] = "Fire -> No Effect"
                    previews[card]["color"] = (180, 80, 80)
                else:
                    previews[card]["tag"] = "Fire -> Incinerates Card"
                    previews[card]["color"] = (231, 76, 60)
                    previews[next_c]["tag"] = "INCINERATED (Destroyed)"
                    previews[next_c]["color"] = (192, 57, 43)

        # 4. Electricity Conduction Interactions
        elif Element.ELECTRICITY in card.elements:
            conducted_count = 0
            for j in range(i + 1, len(cards)):
                target_c = cards[j]
                if Element.METAL in target_c.elements:
                    previews[target_c]["elec_bonus"] += 5
                    previews[target_c]["tag"] = "+5 Metal (from Elec)"
                    previews[target_c]["color"] = (241, 196, 15)
                    conducted_count += 1
                else:
                    break
            if conducted_count > 0:
                previews[card]["tag"] = f"Elec -> Metal (+5x{conducted_count})"
                previews[card]["color"] = (241, 196, 15)

    return previews

class FlipCardApp:
    def __init__(self):
        pygame.init()
        pygame.key.set_repeat(300, 40)
        pygame.display.set_caption("FlipCard Autoplay - Tournaments, Shop & 15-Card Deck Builder")
        
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()

        # Progression State (Loaded from JSON file!)
        self.collection = PlayerCollection.load_from_file()
        self.selected_tournament_deck_name: str = list(self.collection.saved_decks.keys())[0] if self.collection.saved_decks else "Starter 15 Deck"
        self.active_tournament_run: Optional[TournamentRun] = None

        # Card Inspection State (Full card face text display!)
        self.inspected_card_template: Optional[CardTemplate] = CARD_LIBRARY["strike_defend"]

        # Navigation State: 'TOURNAMENTS', 'DECK_BUILDER', 'SHOP', 'COMBAT'
        self.current_screen = "TOURNAMENTS"
        self.status_message = "Welcome! Build a 15-card deck and enter tournaments to earn Gold and Booster Packs."

        # Deck Builder & Shop Scroll State
        self.deck_name_input = "Starter 15 Deck"
        self.is_editing_deck_name = False
        self.lib_scroll_offset = 0
        self.deck_scroll_offset = 0
        self.shop_scroll_offset = 0

        # Dropdown Selector Overlay States
        self.show_tournament_deck_dropdown = False
        self.show_builder_deck_dropdown = False
        self.tourn_deck_scroll_offset = 0
        self.builder_deck_scroll_offset = 0

        # Combat Engine State
        self.game: Optional[Game] = None
        self.card_widgets: List[CardWidget] = []
        self.selected_index: Optional[int] = None
        self.is_autoplay_animating = False
        self.autoplay_generator = None
        self.step_timer = 0.0
        self.active_actor = None
        self.log_history: List[str] = []
        self.log_scroll_offset = 0
        self.log_panel_rect = pygame.Rect(495, 615, 509, 90)

        # Pack Reveal Overlay State
        self.revealed_pack_cards: Optional[List[CardTemplate]] = None

        # Fonts
        self.font_title = pygame.font.SysFont("Segoe UI", 20, bold=True)
        self.font_bold = pygame.font.SysFont("Segoe UI", 13, bold=True)
        self.font_main = pygame.font.SysFont("Segoe UI", 12)
        self.font_small = pygame.font.SysFont("Segoe UI", 11)

        # Top Navigation Buttons
        self.btn_nav_tournaments = Button(pygame.Rect(20, 55, 150, 35), "Tournaments", (41, 128, 185))
        self.btn_nav_deck = Button(pygame.Rect(180, 55, 160, 35), "Deck Builder", (142, 68, 173))
        self.btn_nav_shop = Button(pygame.Rect(350, 55, 150, 35), "Shop & Packs", (230, 126, 34))

        # Combat Control Buttons
        self.btn_flip = Button(pygame.Rect(40, 555, 150, 45), "Flip Card (1 Energy)", (41, 128, 185))
        self.btn_move_left = Button(pygame.Rect(205, 555, 140, 45), "< Move Left", (52, 73, 94))
        self.btn_move_right = Button(pygame.Rect(355, 555, 140, 45), "Move Right >", (52, 73, 94))
        self.btn_end_turn = Button(pygame.Rect(760, 555, 244, 45), "Done Preparing =>", (192, 57, 43))

        # Shop Buttons
        self.btn_buy_pack = Button(pygame.Rect(760, 152, 220, 40), "Buy Pack (100g)", (230, 126, 34))
        self.btn_open_unopened = Button(pygame.Rect(520, 152, 220, 40), "Open Inventory Pack", (46, 204, 113))
        self.btn_close_pack = Button(pygame.Rect(430, 540, 160, 40), "Claim & Close", (46, 204, 113))

        # Deck Builder Action Buttons
        self.btn_new_deck = Button(pygame.Rect(720, 150, 95, 30), "+ New Deck", (41, 128, 185))
        self.btn_save_deck = Button(pygame.Rect(825, 150, 85, 30), "Save", (46, 204, 113))
        self.btn_delete_deck = Button(pygame.Rect(918, 150, 80, 30), "Delete", (192, 57, 43))

    def _draw_scrollbar(self, surface: pygame.Surface, x: int, y: int, height: int, offset: int, total_count: int, visible_count: int = 10):
        """Draws visual scrollbar indicator with thumb positioning and item range text!"""
        if total_count <= visible_count:
            return

        track_rect = pygame.Rect(x, y, 8, height)
        pygame.draw.rect(surface, (35, 42, 60), track_rect, border_radius=4)
        pygame.draw.rect(surface, (60, 70, 95), track_rect, 1, border_radius=4)

        max_offset = max(1, total_count - visible_count)
        thumb_ratio = max(0.15, visible_count / float(total_count))
        thumb_height = max(20, int(height * thumb_ratio))
        
        scroll_percent = min(1.0, max(0.0, offset / float(max_offset)))
        thumb_y = y + int(scroll_percent * (height - thumb_height))

        thumb_rect = pygame.Rect(x, thumb_y, 8, thumb_height)
        pygame.draw.rect(surface, (52, 152, 219), thumb_rect, border_radius=4)

        start_idx = min(total_count, offset + 1)
        end_idx = min(total_count, offset + visible_count)
        range_str = f"({start_idx}-{end_idx} / {total_count})"
        range_txt = self.font_small.render(range_str, True, TEXT_GOLD)
        surface.blit(range_txt, (x - range_txt.get_width() - 8, y - 20))

    def _draw_element_pills(self, surface: pygame.Surface, elements: Set[Element], x: int, y: int):
        if not elements:
            return
        curr_x = x
        for elem in elements:
            col = ELEMENT_COLORS.get(elem.name, (100, 100, 100))
            tag_str = ELEMENT_ICONS.get(elem.name, elem.name[:4])

            pill_rect = pygame.Rect(curr_x, y, 42, 16)
            pygame.draw.rect(surface, col, pill_rect, border_radius=4)

            tag_txt = self.font_small.render(tag_str, True, (20, 20, 20))
            surface.blit(tag_txt, (curr_x + 3, y + 1))
            curr_x += 46

    def _draw_multiline_text(self, surface: pygame.Surface, text: str, font: pygame.font.Font, color: tuple, rect: pygame.Rect, line_spacing: int = 4) -> int:
        """Helper to render word-wrapped multi-line text cleanly inside bounding rect!"""
        words = text.split(' ')
        lines = []
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word])
            if font.size(test_line)[0] <= rect.width:
                current_line.append(word)
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))

        y = rect.y
        for line in lines:
            if y + font.get_height() > rect.y + rect.height:
                break
            txt_sf = font.render(line, True, color)
            surface.blit(txt_sf, (rect.x, y))
            y += font.get_height() + line_spacing
        return y

    def _render_card_inspection_panel(self, surface: pygame.Surface, tmpl: CardTemplate, rect: pygame.Rect):
        """Renders comprehensive full-text card inspection panel with responsive layout for Deck Builder & Shop!"""
        pygame.draw.rect(surface, PANEL_BG, rect, border_radius=8)
        pygame.draw.rect(surface, TEXT_GOLD, rect, 2, border_radius=8)

        is_vertical = rect.height > 300

        if is_vertical:
            # ---------------------------------------------------------
            # Vertical Responsive Layout (Shop Panel: w=484, h=475)
            # ---------------------------------------------------------
            # Line 1: Title
            t_title = self.font_title.render(f"INSPECTION: {tmpl.name}", True, TEXT_GOLD)
            surface.blit(t_title, (rect.x + 15, rect.y + 12))

            # Line 2: Rarity + Elements + Pricing & Owned Info
            r_col = RARITY_COLORS[tmpl.rarity.name]
            rb_rect = pygame.Rect(rect.x + 15, rect.y + 42, 80, 20)
            pygame.draw.rect(surface, r_col, rb_rect, border_radius=4)
            rb_txt = self.font_small.render(tmpl.rarity.name, True, (20, 20, 20))
            surface.blit(rb_txt, (rect.x + 22, rect.y + 44))

            self._draw_element_pills(surface, tmpl.elements, rect.x + 105, rect.y + 44)

            owned = self.collection.owned_counts.get(tmpl.id, 0)
            max_c = get_max_owned_capacity(tmpl.rarity)
            cap_str = "Unlimited" if tmpl.rarity == Rarity.BASIC else f"Owned: {owned}/{max_c}"
            pr_str = f"Buy: {tmpl.buy_price}g | Sell: {tmpl.sell_price}g ({cap_str})"
            pr_txt = self.font_bold.render(pr_str, True, TEXT_WHITE)
            surface.blit(pr_txt, (rect.x + rect.width - pr_txt.get_width() - 15, rect.y + 44))

            top_face = PREDEFINED_FACES.get(tmpl.top_type.lower())
            bot_face = PREDEFINED_FACES.get(tmpl.bottom_type.lower())

            if top_face and bot_face:
                # Top Face Sub-Box (Full width: 454px)
                top_box = pygame.Rect(rect.x + 15, rect.y + 75, rect.width - 30, 95)
                pygame.draw.rect(surface, (45, 52, 75), top_box, border_radius=6)
                pygame.draw.rect(surface, (70, 80, 110), top_box, 1, border_radius=6)

                tf_hdr = self.font_bold.render(f"TOP FACE: \"{top_face.name}\" ({top_face.effect_type.name})", True, TEXT_GOLD)
                surface.blit(tf_hdr, (top_box.x + 10, top_box.y + 8))

                tf_tgt = self.font_small.render(f"Target: {top_face.target_type.name} | Base: {top_face.value}", True, TEXT_MUTED)
                surface.blit(tf_tgt, (top_box.x + top_box.width - tf_tgt.get_width() - 10, top_box.y + 8))

                desc_rect = pygame.Rect(top_box.x + 10, top_box.y + 32, top_box.width - 20, 55)
                self._draw_multiline_text(surface, get_face_description_text(top_face), self.font_main, TEXT_WHITE, desc_rect)

                # Bottom Face Sub-Box (Full width: 454px)
                bot_box = pygame.Rect(rect.x + 15, rect.y + 180, rect.width - 30, 95)
                pygame.draw.rect(surface, (32, 38, 55), bot_box, border_radius=6)
                pygame.draw.rect(surface, (70, 80, 110), bot_box, 1, border_radius=6)

                bf_hdr = self.font_bold.render(f"BOTTOM FACE: \"{bot_face.name}\" ({bot_face.effect_type.name})", True, TEXT_GOLD)
                surface.blit(bf_hdr, (bot_box.x + 10, bot_box.y + 8))

                bf_tgt = self.font_small.render(f"Target: {bot_face.target_type.name} | Base: {bot_face.value}", True, TEXT_MUTED)
                surface.blit(bf_tgt, (bot_box.x + bot_box.width - bf_tgt.get_width() - 10, bot_box.y + 8))

                b_desc_rect = pygame.Rect(bot_box.x + 10, bot_box.y + 32, bot_box.width - 20, 55)
                self._draw_multiline_text(surface, get_face_description_text(bot_face), self.font_main, TEXT_WHITE, b_desc_rect)

            # Passive & Elemental Traits Box
            pass_box = pygame.Rect(rect.x + 15, rect.y + 285, rect.width - 30, 175)
            pygame.draw.rect(surface, (25, 35, 45), pass_box, border_radius=6)
            pygame.draw.rect(surface, (46, 117, 89), pass_box, 1, border_radius=6)

            pass_hdr = self.font_bold.render("PASSIVE & ELEMENTAL TRAITS:", True, TEXT_GREEN)
            surface.blit(pass_hdr, (pass_box.x + 10, pass_box.y + 8))

            pass_desc_rect = pygame.Rect(pass_box.x + 10, pass_box.y + 30, pass_box.width - 20, 135)
            self._draw_multiline_text(surface, get_element_passive_notes(tmpl.elements), self.font_main, TEXT_WHITE, pass_desc_rect)

        else:
            # ---------------------------------------------------------
            # Horizontal Responsive Layout (Deck Builder View: w=984, h=185)
            # ---------------------------------------------------------
            t_title = self._fit_text_to_width(self.font_title, f"INSPECTION: {tmpl.name}", 320)
            surface.blit(t_title, (rect.x + 15, rect.y + 10))

            r_col = RARITY_COLORS[tmpl.rarity.name]
            rb_rect = pygame.Rect(rect.x + 345, rect.y + 12, 80, 20)
            pygame.draw.rect(surface, r_col, rb_rect, border_radius=4)
            rb_txt = self.font_small.render(tmpl.rarity.name, True, (20, 20, 20))
            surface.blit(rb_txt, (rect.x + 353, rect.y + 14))

            self._draw_element_pills(surface, tmpl.elements, rect.x + 435, rect.y + 14, compact=True)

            owned = self.collection.owned_counts.get(tmpl.id, 0)
            max_c = get_max_owned_capacity(tmpl.rarity)
            cap_str = "Unlimited" if tmpl.rarity == Rarity.BASIC else f"Owned: {owned}/{max_c}"
            pr_str = f"Buy: {tmpl.buy_price}g | Sell: {tmpl.sell_price}g ({cap_str})"
            pr_txt = self.font_bold.render(pr_str, True, TEXT_WHITE)
            surface.blit(pr_txt, (rect.x + rect.width - pr_txt.get_width() - 15, rect.y + 14))

            top_face = PREDEFINED_FACES.get(tmpl.top_type.lower())
            bot_face = PREDEFINED_FACES.get(tmpl.bottom_type.lower())

            if top_face and bot_face:
                box_w = (rect.width - 40) // 2

                # Top Face Sub-Box
                top_box = pygame.Rect(rect.x + 15, rect.y + 40, box_w, 105)
                pygame.draw.rect(surface, (45, 52, 75), top_box, border_radius=6)
                pygame.draw.rect(surface, (70, 80, 110), top_box, 1, border_radius=6)

                tf_hdr = self.font_bold.render(f"TOP FACE: \"{top_face.name}\" ({top_face.effect_type.name})", True, TEXT_GOLD)
                surface.blit(tf_hdr, (top_box.x + 10, top_box.y + 6))

                tf_tgt = self.font_small.render(f"Target: {top_face.target_type.name} | Base: {top_face.value}", True, TEXT_MUTED)
                surface.blit(tf_tgt, (top_box.x + top_box.width - tf_tgt.get_width() - 10, top_box.y + 6))

                desc_rect = pygame.Rect(top_box.x + 10, top_box.y + 28, top_box.width - 20, 70)
                self._draw_multiline_text(surface, get_face_description_text(top_face), self.font_main, TEXT_WHITE, desc_rect)

                # Bottom Face Sub-Box
                bot_box = pygame.Rect(rect.x + 25 + box_w, rect.y + 40, box_w, 105)
                pygame.draw.rect(surface, (32, 38, 55), bot_box, border_radius=6)
                pygame.draw.rect(surface, (70, 80, 110), bot_box, 1, border_radius=6)

                bf_hdr = self.font_bold.render(f"BOTTOM FACE: \"{bot_face.name}\" ({bot_face.effect_type.name})", True, TEXT_GOLD)
                surface.blit(bf_hdr, (bot_box.x + 10, bot_box.y + 6))

                bf_tgt = self.font_small.render(f"Target: {bot_face.target_type.name} | Base: {bot_face.value}", True, TEXT_MUTED)
                surface.blit(bf_tgt, (bot_box.x + bot_box.width - bf_tgt.get_width() - 10, bot_box.y + 6))

                b_desc_rect = pygame.Rect(bot_box.x + 10, bot_box.y + 28, bot_box.width - 20, 70)
                self._draw_multiline_text(surface, get_face_description_text(bot_face), self.font_main, TEXT_WHITE, b_desc_rect)

            pass_rect = pygame.Rect(rect.x + 15, rect.y + 152, rect.width - 30, 28)
            self._draw_multiline_text(surface, f"Passive / Traits: {get_element_passive_notes(tmpl.elements)}", self.font_bold, TEXT_GREEN, pass_rect)

    def _start_combat_match(self, enemies: List[Enemy], player_hp: int = 50, deck_ids: Optional[List[str]] = None):
        player = Player("Hero", hp=player_hp, starting_energy=3)
        
        # Build stage deck (preserving persistent Evergreen growth & Fire incinerations if in a tournament!)
        if self.active_tournament_run:
            deck_cards = self.active_tournament_run.build_stage_deck()
        else:
            deck_cards = self.collection.build_deck_objects(deck_ids)

        self.game = Game(player, enemies, deck_cards, verbose=True)
        self.game.start_turn()
        self.selected_index = None
        self.is_autoplay_animating = False
        self.active_actor = None
        stage_num = self.active_tournament_run.current_stage + 1 if self.active_tournament_run else 1
        max_stages = self.active_tournament_run.max_stages if self.active_tournament_run else 1
        stage_header = f"=== TOURNAMENT STAGE {stage_num}/{max_stages} BATTLE START ==="
        
        if not self.active_tournament_run or stage_num == 1:
            self.log_history = [stage_header]
        else:
            self.log_history.append("")
            self.log_history.append(stage_header)
        
        self.log_scroll_offset = max(0, len(self.log_history) - 4)
        self._sync_hand_widgets()
        self.current_screen = "COMBAT"

    def _sync_hand_widgets(self):
        """Dynamically positions and scales up to 10 hand cards cleanly on screen!"""
        if not self.game:
            return
        new_widgets = []
        hand_cards = self.game.hand.cards
        num_cards = len(hand_cards)

        if num_cards <= 0:
            self.card_widgets = []
            return

        # Dynamic spacing for up to 10 cards
        if num_cards <= 6:
            spacing = CARD_WIDTH + 15
            total_width = num_cards * spacing - 15
            start_x = max(40, (WINDOW_WIDTH - total_width) // 2)
        else:
            # Overlap cards evenly within 940px (between x=40 and x=980)
            max_avail_w = 940 - CARD_WIDTH
            spacing = max(65, int(max_avail_w / float(num_cards - 1)))
            total_width = (num_cards - 1) * spacing + CARD_WIDTH
            start_x = 40

        y_pos = 330

        for i, card in enumerate(hand_cards):
            target_x = start_x + i * spacing
            widget = next((w for w in self.card_widgets if w.card == card), None)
            if not widget:
                widget = CardWidget(card, target_x, y_pos)
            else:
                widget.target_x = target_x
                widget.target_y = y_pos
                widget.x = target_x
                widget.y = y_pos
            widget.is_selected = (not self.is_autoplay_animating) and (i == self.selected_index)
            new_widgets.append(widget)
            
        self.card_widgets = new_widgets
        if self.selected_index is not None and self.selected_index >= len(hand_cards):
            self.selected_index = len(hand_cards) - 1 if hand_cards else None

    def _add_drawn_card_widget(self, card: Card):
        """Dynamically appends a newly drawn card into hand widgets visualization during turn resolution!"""
        if any(w.card == card for w in self.card_widgets):
            return

        hand_cards = list(w.card for w in self.card_widgets) + [card]
        num_cards = len(hand_cards)

        if num_cards <= 6:
            spacing = CARD_WIDTH + 15
            total_width = num_cards * spacing - 15
            start_x = max(40, (WINDOW_WIDTH - total_width) // 2)
        else:
            max_avail_w = 940 - CARD_WIDTH
            spacing = max(65, int(max_avail_w / float(num_cards - 1)))
            start_x = 40

        y_pos = 330

        for i, w in enumerate(self.card_widgets):
            w.target_x = start_x + i * spacing
            w.target_y = y_pos
            w.x = start_x + i * spacing
            w.y = y_pos

        new_x = start_x + (num_cards - 1) * spacing
        new_widget = CardWidget(card, new_x, y_pos)
        self.card_widgets.append(new_widget)

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0
            
            if self.current_screen == "COMBAT" and self.is_autoplay_animating:
                now = time.time()
                
                all_enemies_dead = not any(e.is_alive for e in self.game.enemies)
                step_interval = 0.15 if all_enemies_dead else 0.40

                if now - self.step_timer >= step_interval:
                    self.step_timer = now
                    try:
                        step = next(self.autoplay_generator)
                        self._process_step(step)
                    except StopIteration:
                        self.is_autoplay_animating = False
                        self.active_actor = None

                        self.selected_index = None
                        for w in self.card_widgets:
                            w.is_selected = False

                        # Update persistent tournament states if active
                        if self.active_tournament_run and self.game:
                            self.active_tournament_run.update_persistent_states_after_match(self.game)

                        if not self.game.player.is_alive:
                            self.status_message = "DEFEAT! You were knocked out in the tournament dungeon."
                            if self.active_tournament_run:
                                self.collection.record_tournament_loss(self.active_tournament_run.tier.id)
                            self.active_tournament_run = None
                            self.current_screen = "TOURNAMENTS"
                        elif not any(e.is_alive for e in self.game.enemies):
                            if self.active_tournament_run:
                                rem_hp = self.game.player.hp
                                self.collection.record_stage_cleared()
                                self.active_tournament_run.advance_stage(rem_hp)

                                if self.active_tournament_run.is_finished():
                                    tier_id = self.active_tournament_run.tier.id
                                    gold_reward, packs_reward = self.active_tournament_run.claim_tournament_rewards(self.collection)
                                    self.collection.record_tournament_win(tier_id, gold_reward, packs_reward)
                                    self.status_message = f"VICTORY! Tournament Completed! Earned {gold_reward} Gold and +{packs_reward} Unopened Pack(s)!"
                                    self.active_tournament_run = None
                                    self.current_screen = "TOURNAMENTS"
                                else:
                                    next_enemies = self.active_tournament_run.get_current_stage_enemies()
                                    stage_idx = self.active_tournament_run.current_stage
                                    self.status_message = f"STAGE CLEARED! Advancing to Stage {stage_idx + 1}/{self.active_tournament_run.max_stages}..."
                                    self._start_combat_match(next_enemies, player_hp=rem_hp)
                        else:
                            self.game.start_turn()
                            self._sync_hand_widgets()
                            self._update_button_states()

            # Event Handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if self.current_screen == "DECK_BUILDER" and self.is_editing_deck_name:
                        if event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                            self.is_editing_deck_name = False
                        elif event.key == pygame.K_BACKSPACE:
                            if event.mod & pygame.KMOD_CTRL:
                                self.deck_name_input = ""
                            else:
                                self.deck_name_input = self.deck_name_input[:-1]
                        else:
                            if len(self.deck_name_input) < 20 and event.unicode.isprintable():
                                self.deck_name_input += event.unicode
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self._handle_click(event.pos)
                elif event.type == pygame.MOUSEMOTION:
                    self._handle_hover(event.pos)
                elif event.type == pygame.MOUSEWHEEL:
                    m_pos = pygame.mouse.get_pos()
                    if self.show_tournament_deck_dropdown:
                        max_o = max(0, len(self.collection.saved_decks) - 5)
                        self.tourn_deck_scroll_offset = max(0, min(max_o, self.tourn_deck_scroll_offset - event.y))
                    elif self.show_builder_deck_dropdown:
                        max_o = max(0, len(self.collection.saved_decks) - 5)
                        self.builder_deck_scroll_offset = max(0, min(max_o, self.builder_deck_scroll_offset - event.y))
                    elif self.current_screen == "COMBAT" and self.log_panel_rect.collidepoint(m_pos):
                        max_offset = max(0, len(self.log_history) - 4)
                        self.log_scroll_offset = max(0, min(max_offset, self.log_scroll_offset - event.y))
                    elif self.current_screen == "DECK_BUILDER":
                        if m_pos[0] < 510:
                            max_offset = max(0, len(CARD_LIBRARY) - 8)
                            self.lib_scroll_offset = max(0, min(max_offset, self.lib_scroll_offset - event.y))
                        else:
                            unique_deck_entries = len(set(self.collection.active_deck_ids))
                            max_offset = max(0, unique_deck_entries - 7)
                            self.deck_scroll_offset = max(0, min(max_offset, self.deck_scroll_offset - event.y))
                    elif self.current_screen == "SHOP":
                        non_basic_count = sum(1 for t in CARD_LIBRARY.values() if t.rarity != Rarity.BASIC)
                        max_offset = max(0, non_basic_count - 10)
                        self.shop_scroll_offset = max(0, min(max_offset, self.shop_scroll_offset - event.y))

            self._render()
            pygame.display.flip()

        pygame.quit()

    def _process_step(self, step: dict):
        logs = step.get("logs", [])
        for l in logs:
            self.log_history.append(l)
        self.log_scroll_offset = max(0, len(self.log_history) - 4)

        if step["type"] == "DRAW":
            for d_card in step.get("drawn_cards", []):
                self._add_drawn_card_widget(d_card)
        elif step["type"] == "CARD":
            card = step["card"]
            self.active_actor = card
            if not any(w.card == card for w in self.card_widgets):
                self._add_drawn_card_widget(card)
        elif step["type"] == "ENEMY":
            self.active_actor = step["enemy"]

    def _handle_hover(self, pos: tuple):
        if self.current_screen != "COMBAT":
            for b in [self.btn_nav_tournaments, self.btn_nav_deck, self.btn_nav_shop]:
                b.is_hovered = b.rect.collidepoint(pos)

        if self.current_screen == "COMBAT":
            for b in [self.btn_flip, self.btn_move_left, self.btn_move_right, self.btn_end_turn]:
                b.is_hovered = b.rect.collidepoint(pos)
            for w in self.card_widgets:
                w.is_hovered = w.rect.collidepoint(pos)
        elif self.current_screen == "DECK_BUILDER":
            self.btn_new_deck.is_hovered = self.btn_new_deck.rect.collidepoint(pos)
            self.btn_save_deck.is_hovered = self.btn_save_deck.rect.collidepoint(pos)
            self.btn_delete_deck.is_hovered = self.btn_delete_deck.rect.collidepoint(pos)

            # Check hover over collection library list items
            lib_items = list(CARD_LIBRARY.items())[self.lib_scroll_offset : self.lib_scroll_offset + 8]
            y_item = 180
            for cid, tmpl in lib_items:
                item_rect = pygame.Rect(35, y_item, 450, 36)
                if item_rect.collidepoint(pos):
                    self.inspected_card_template = tmpl
                    break
                y_item += 40

            # Check hover over active deck list items
            unique_ids = []
            for cid in self.collection.active_deck_ids:
                if cid not in unique_ids:
                    unique_ids.append(cid)
            visible_deck_ids = unique_ids[self.deck_scroll_offset : self.deck_scroll_offset + 7]
            y_deck = 210
            for cid in visible_deck_ids:
                item_rect = pygame.Rect(535, y_deck, 450, 36)
                if item_rect.collidepoint(pos):
                    self.inspected_card_template = CARD_LIBRARY.get(cid)
                    break
                y_deck += 40

        elif self.current_screen == "SHOP":
            self.btn_buy_pack.is_hovered = self.btn_buy_pack.rect.collidepoint(pos)
            self.btn_open_unopened.is_hovered = self.btn_open_unopened.rect.collidepoint(pos)
            if self.revealed_pack_cards:
                self.btn_close_pack.is_hovered = self.btn_close_pack.rect.collidepoint(pos)

            non_basic_items = [item for item in CARD_LIBRARY.items() if item[1].rarity != Rarity.BASIC]
            visible_shop_items = non_basic_items[self.shop_scroll_offset : self.shop_scroll_offset + 10]
            y_shop = 265
            for cid, tmpl in visible_shop_items:
                item_rect = pygame.Rect(35, y_shop, 470, 38)
                if item_rect.collidepoint(pos):
                    self.inspected_card_template = tmpl
                    break
                y_shop += 42

    def _handle_click(self, pos: tuple):
        if self.show_tournament_deck_dropdown:
            d_box = pygame.Rect(210, 132, 380, 220)
            if d_box.collidepoint(pos):
                s_decks = list(self.collection.saved_decks.keys())[self.tourn_deck_scroll_offset : self.tourn_deck_scroll_offset + 5]
                y_item = 168
                for s_name in s_decks:
                    item_rect = pygame.Rect(215, y_item, 370, 32)
                    if item_rect.collidepoint(pos):
                        self.selected_tournament_deck_name = s_name
                        self.status_message = f"Selected '{s_name}' for Tournament battles!"
                        self.show_tournament_deck_dropdown = False
                        return
                    y_item += 36
                return
            else:
                self.show_tournament_deck_dropdown = False
                return

        if self.show_builder_deck_dropdown:
            d_box = pygame.Rect(535, 138, 440, 230)
            if d_box.collidepoint(pos):
                s_items = list(self.collection.saved_decks.items())[self.builder_deck_scroll_offset : self.builder_deck_scroll_offset + 5]
                y_item = 175
                for s_name, s_ids in s_items:
                    load_btn = pygame.Rect(840, y_item + 2, 60, 26)
                    del_btn = pygame.Rect(908, y_item + 2, 60, 26)

                    if load_btn.collidepoint(pos):
                        self.collection.active_deck_ids = list(s_ids)
                        self.deck_name_input = s_name
                        self.status_message = f"Loaded deck '{s_name}' into Deck Builder."
                        self.show_builder_deck_dropdown = False
                        return
                    elif del_btn.collidepoint(pos):
                        if len(self.collection.saved_decks) <= 1:
                            self.status_message = "Cannot delete deck! You must keep at least 1 saved deck."
                        else:
                            del self.collection.saved_decks[s_name]
                            if self.selected_tournament_deck_name == s_name:
                                self.selected_tournament_deck_name = list(self.collection.saved_decks.keys())[0]
                            self.status_message = f"Deleted saved deck '{s_name}'."
                        return
                    y_item += 36
                return
            else:
                self.show_builder_deck_dropdown = False
                return

        if self.current_screen != "COMBAT":
            if self.btn_nav_tournaments.rect.collidepoint(pos):
                self.current_screen = "TOURNAMENTS"
                return
            elif self.btn_nav_deck.rect.collidepoint(pos):
                self.current_screen = "DECK_BUILDER"
                return
            elif self.btn_nav_shop.rect.collidepoint(pos):
                self.current_screen = "SHOP"
                return

        if self.current_screen == "TOURNAMENTS":
            dropdown_btn_rect = pygame.Rect(210, 132, 380, 30)
            if dropdown_btn_rect.collidepoint(pos):
                self.show_tournament_deck_dropdown = not self.show_tournament_deck_dropdown
                return

            y_offset = 175
            for tier in TOURNAMENT_TIERS:
                btn_rect = pygame.Rect(760, y_offset + 25, 200, 40)
                if btn_rect.collidepoint(pos):
                    target_deck_ids = self.collection.saved_decks.get(self.selected_tournament_deck_name, [])
                    valid, v_msg = validate_deck(target_deck_ids, self.collection)
                    if not valid:
                        self.status_message = f"Cannot Enter! Selected deck '{self.selected_tournament_deck_name}' is invalid: {v_msg}"
                        return

                    if self.collection.gold < tier.entry_fee:
                        self.status_message = f"Cannot afford {tier.name}! Needs {tier.entry_fee} Gold."
                    else:
                        self.collection.gold -= tier.entry_fee
                        self.collection.record_tournament_entry(tier.id)
                        self.active_tournament_run = TournamentRun(tier, player_hp=50, starting_deck_ids=target_deck_ids)
                        first_enemies = self.active_tournament_run.get_current_stage_enemies()
                        self.status_message = f"Entered {tier.name}! Starting Stage 1/{len(tier.stages_enemy_lineups)}..."
                        self._start_combat_match(first_enemies, player_hp=50, deck_ids=target_deck_ids)
                    return
                y_offset += 160

        elif self.current_screen == "DECK_BUILDER":
            load_dd_btn = pygame.Rect(535, 105, 460, 28)
            if load_dd_btn.collidepoint(pos):
                self.show_builder_deck_dropdown = not self.show_builder_deck_dropdown
                return

            input_rect = pygame.Rect(535, 150, 175, 30)
            if input_rect.collidepoint(pos):
                self.is_editing_deck_name = True
                return
            else:
                self.is_editing_deck_name = False

            if self.btn_new_deck.rect.collidepoint(pos):
                self.collection.active_deck_ids = []
                new_deck_name = f"Custom Deck {len(self.collection.saved_decks) + 1}"
                self.deck_name_input = new_deck_name
                self.status_message = f"Created blank deck '{new_deck_name}'. Select 15 cards from collection to complete!"
                return

            if self.btn_save_deck.rect.collidepoint(pos):
                d_name = self.deck_name_input.strip() or "Custom Deck"
                success, msg = self.collection.save_deck(d_name, self.collection.active_deck_ids)
                self.status_message = msg
                if success:
                    self.selected_tournament_deck_name = d_name
                return

            if self.btn_delete_deck.rect.collidepoint(pos):
                d_name = self.deck_name_input.strip()
                if d_name in self.collection.saved_decks:
                    if len(self.collection.saved_decks) <= 1:
                        self.status_message = "Cannot delete deck! You must keep at least 1 saved deck."
                    else:
                        del self.collection.saved_decks[d_name]
                        first_remaining = list(self.collection.saved_decks.keys())[0]
                        self.collection.active_deck_ids = list(self.collection.saved_decks[first_remaining])
                        self.deck_name_input = first_remaining
                        self.selected_tournament_deck_name = first_remaining
                        self.status_message = f"Deleted deck '{d_name}'. Loaded '{first_remaining}'."
                else:
                    self.status_message = f"Deck '{d_name}' is not saved yet."
                return

            lib_items = list(CARD_LIBRARY.items())[self.lib_scroll_offset : self.lib_scroll_offset + 8]
            y_item = 180
            for cid, tmpl in lib_items:
                add_btn_rect = pygame.Rect(455, y_item + 3, 30, 24)
                if add_btn_rect.collidepoint(pos):
                    self._try_add_card_to_active_deck(cid, tmpl)
                    return
                y_item += 40

            unique_ids = []
            for cid in self.collection.active_deck_ids:
                if cid not in unique_ids:
                    unique_ids.append(cid)

            visible_deck_ids = unique_ids[self.deck_scroll_offset : self.deck_scroll_offset + 7]
            y_deck = 210
            for cid in visible_deck_ids:
                tmpl = CARD_LIBRARY.get(cid)
                if not tmpl:
                    continue

                minus_btn = pygame.Rect(915, y_deck + 4, 28, 24)
                plus_btn = pygame.Rect(950, y_deck + 4, 28, 24)

                if minus_btn.collidepoint(pos):
                    if cid in self.collection.active_deck_ids:
                        self.collection.active_deck_ids.remove(cid)
                        self.status_message = f"Removed 1x '{tmpl.name}' from deck."
                    return
                elif plus_btn.collidepoint(pos):
                    self._try_add_card_to_active_deck(cid, tmpl)
                    return

                y_deck += 40

        elif self.current_screen == "SHOP":
            if self.revealed_pack_cards:
                if self.btn_close_pack.rect.collidepoint(pos):
                    self.revealed_pack_cards = None
                return

            if self.btn_buy_pack.rect.collidepoint(pos):
                success, msg, cards = ShopManager.buy_pack(self.collection)
                self.status_message = msg
                if success:
                    self.revealed_pack_cards = cards
                return

            if self.btn_open_unopened.rect.collidepoint(pos):
                success, msg, cards = ShopManager.open_unopened_pack(self.collection)
                self.status_message = msg
                if success:
                    self.revealed_pack_cards = cards
                return

            non_basic_items = [item for item in CARD_LIBRARY.items() if item[1].rarity != Rarity.BASIC]
            visible_shop_items = non_basic_items[self.shop_scroll_offset : self.shop_scroll_offset + 10]

            y_shop = 265
            for cid, tmpl in visible_shop_items:
                buy_btn = pygame.Rect(390, y_shop + 4, 55, 26)
                sell_btn = pygame.Rect(450, y_shop + 4, 55, 26)

                if buy_btn.collidepoint(pos):
                    success, msg = ShopManager.buy_single_card(self.collection, cid)
                    self.status_message = msg
                    return
                elif sell_btn.collidepoint(pos):
                    success, msg = ShopManager.sell_single_card(self.collection, cid)
                    self.status_message = msg
                    return
                y_shop += 42

        elif self.current_screen == "COMBAT" and self.game and not self.is_autoplay_animating:
            for i, w in enumerate(self.card_widgets):
                if w.rect.collidepoint(pos):
                    self.selected_index = i
                    self._update_button_states()
                    self._sync_hand_widgets()
                    return

            if self.btn_flip.rect.collidepoint(pos) and self.selected_index is not None:
                if self.game.spend_energy_to_flip(self.selected_index):
                    self._sync_hand_widgets()
                    self._update_button_states()
            elif self.btn_move_left.rect.collidepoint(pos) and self.selected_index is not None:
                if self.selected_index > 0:
                    old_i = self.selected_index
                    new_i = self.selected_index - 1
                    if self.game.spend_energy_to_rearrange(old_i, new_i):
                        self.selected_index = new_i
                        self._sync_hand_widgets()
                        self._update_button_states()
            elif self.btn_move_right.rect.collidepoint(pos) and self.selected_index is not None:
                if self.selected_index < len(self.card_widgets) - 1:
                    old_i = self.selected_index
                    new_i = self.selected_index + 1
                    if self.game.spend_energy_to_rearrange(old_i, new_i):
                        self.selected_index = new_i
                        self._sync_hand_widgets()
                        self._update_button_states()
            elif self.btn_end_turn.rect.collidepoint(pos):
                self.selected_index = None
                for w in self.card_widgets:
                    w.is_selected = False
                self._trigger_autoplay()

    def _try_add_card_to_active_deck(self, cid: str, tmpl: CardTemplate):
        if len(self.collection.active_deck_ids) >= TARGET_DECK_SIZE:
            self.status_message = f"Cannot add card! Deck is already at max {TARGET_DECK_SIZE} cards."
            return

        deck_count = self.collection.active_deck_ids.count(cid)
        owned = self.collection.owned_counts.get(cid, 0)

        if tmpl.rarity != Rarity.BASIC and deck_count >= owned:
            self.status_message = f"You only own {owned} copy/copies of '{tmpl.name}'."
        elif tmpl.rarity == Rarity.COMMON and deck_count >= 3:
            self.status_message = f"Cannot include more than 3 copies of Common card '{tmpl.name}'."
        elif tmpl.rarity == Rarity.UNCOMMON and deck_count >= 2:
            self.status_message = f"Cannot include more than 2 copies of Uncommon card '{tmpl.name}'."
        elif tmpl.rarity == Rarity.RARE and deck_count >= 1:
            self.status_message = f"Cannot include more than 1 copy of Rare card '{tmpl.name}'."
        else:
            self.collection.active_deck_ids.append(cid)
            self.status_message = f"Added '{tmpl.name}' to deck."

    def _update_button_states(self):
        if self.game and self.selected_index is not None and 0 <= self.selected_index < len(self.game.hand.cards):
            card = self.game.hand.cards[self.selected_index]
            flip_cost = self.game.get_flip_cost(card)
            rearrange_cost = self.game.get_rearrange_cost(card)

            if Element.ICE in card.elements:
                self.btn_flip.text = "Flip (BLOCKED)"
            else:
                self.btn_flip.text = f"Flip ({flip_cost} Energy)"

            self.btn_move_left.text = f"< Move ({rearrange_cost} Energy)"
            self.btn_move_right.text = f"Move > ({rearrange_cost} Energy)"

    def _trigger_autoplay(self):
        if not self.game:
            return
        self.is_autoplay_animating = True
        self.selected_index = None
        for w in self.card_widgets:
            w.is_selected = False
        self.log_history.clear()
        self.log_history.append("--- AUTOPLAY PHASE STARTED ---")
        self.log_scroll_offset = 0
        self.autoplay_generator = self.game.generate_turn_steps()
        self.step_timer = time.time() - 1.0

    def _render(self):
        self.screen.fill(BG_DARK)

        header_rect = pygame.Rect(10, 10, WINDOW_WIDTH - 20, 85)
        pygame.draw.rect(self.screen, PANEL_BG, header_rect, border_radius=8)

        title_txt = self.font_title.render("FLIPCARD AUTOPLAY", True, TEXT_GOLD)
        self.screen.blit(title_txt, (20, 20))

        gold_txt = self.font_title.render(f"Gold: {self.collection.gold}g  |  Packs: {self.collection.unopened_packs_count}", True, TEXT_GOLD)
        self.screen.blit(gold_txt, (700, 20))

        status_txt = self.font_small.render(self.status_message, True, TEXT_WHITE)
        self.screen.blit(status_txt, (230, 25))

        if self.current_screen != "COMBAT":
            self.btn_nav_tournaments.draw(self.screen, self.font_bold, enabled=(self.current_screen != "TOURNAMENTS"))
            self.btn_nav_deck.draw(self.screen, self.font_bold, enabled=(self.current_screen != "DECK_BUILDER"))
            self.btn_nav_shop.draw(self.screen, self.font_bold, enabled=(self.current_screen != "SHOP"))
        else:
            stg_info = f"Stage {self.active_tournament_run.current_stage + 1}/{self.active_tournament_run.max_stages}" if self.active_tournament_run else ""
            c_banner = self.font_bold.render(f"ACTIVE TOURNAMENT BATTLE ({stg_info}) - Complete combat to return to Hub!", True, TEXT_GOLD)
            self.screen.blit(c_banner, (20, 62))

        if self.current_screen == "TOURNAMENTS":
            self._render_tournaments_screen()
        elif self.current_screen == "DECK_BUILDER":
            self._render_deck_builder_screen()
        elif self.current_screen == "SHOP":
            self._render_shop_screen()
        elif self.current_screen == "COMBAT":
            self._render_combat_screen()

        # Render Dropdown Overlays
        if self.show_tournament_deck_dropdown:
            self._render_tournament_deck_dropdown()
        elif self.show_builder_deck_dropdown:
            self._render_builder_deck_dropdown()

    # ---------------------------------------------------------
    # Screen Renderers
    # ---------------------------------------------------------

    def _render_tournaments_screen(self):
        lbl = self.font_title.render("SELECT TOURNAMENT DUNGEON & ACTIVE DECK", True, TEXT_WHITE)
        self.screen.blit(lbl, (30, 105))

        s_lbl = self.font_bold.render("Active Tournament Deck:", True, TEXT_GOLD)
        self.screen.blit(s_lbl, (30, 138))

        # Clean Dropdown Selector Button
        d_btn_rect = pygame.Rect(210, 132, 380, 30)
        pygame.draw.rect(self.screen, (45, 52, 75), d_btn_rect, border_radius=4)
        pygame.draw.rect(self.screen, TEXT_GOLD, d_btn_rect, 1, border_radius=4)

        cur_deck_ids = self.collection.saved_decks.get(self.selected_tournament_deck_name, [])
        is_v, _ = validate_deck(cur_deck_ids, self.collection)
        v_tag = f"({len(cur_deck_ids)}/15 Cards)" + (" [VALID]" if is_v else " [INVALID]")
        
        btn_txt = self.font_bold.render(f"{self.selected_tournament_deck_name} {v_tag}  [Change Deck v]", True, TEXT_WHITE)
        self.screen.blit(btn_txt, (220, 138))

        # Career Statistics Summary Box
        stats_panel = pygame.Rect(600, 105, 394, 60)
        pygame.draw.rect(self.screen, PANEL_BG, stats_panel, border_radius=6)
        pygame.draw.rect(self.screen, TEXT_GOLD, stats_panel, 1, border_radius=6)

        st = self.collection.stats
        won = st.get("tournaments_won", 0)
        lost = st.get("tournaments_lost", 0)
        entered = st.get("tournaments_entered", 0)
        cleared = st.get("stages_cleared", 0)

        s_hdr = self.font_bold.render(f"CAREER STATS: {won} Wins / {lost} Losses ({entered} Runs)", True, TEXT_GOLD)
        self.screen.blit(s_hdr, (610, 112))

        s_sub = self.font_small.render(f"Stages Cleared: {cleared}  |  Packs Opened: {st.get('total_packs_opened', 0)}", True, TEXT_WHITE)
        self.screen.blit(s_sub, (610, 138))

        y_pos = 175
        t_records = self.collection.stats.get("tier_records", {})
        for tier in TOURNAMENT_TIERS:
            card_rect = pygame.Rect(30, y_pos, WINDOW_WIDTH - 60, 140)
            pygame.draw.rect(self.screen, PANEL_BG, card_rect, border_radius=8)
            pygame.draw.rect(self.screen, (70, 80, 110), card_rect, 2, border_radius=8)

            t_name = self.font_title.render(tier.name, True, TEXT_GOLD)
            self.screen.blit(t_name, (50, y_pos + 15))

            t_rec = t_records.get(tier.id, {"entered": 0, "wins": 0, "losses": 0})
            rec_str = f"Record: {t_rec.get('wins', 0)}W / {t_rec.get('losses', 0)}L ({t_rec.get('entered', 0)} Runs)"
            rec_txt = self.font_bold.render(rec_str, True, TEXT_GOLD)
            self.screen.blit(rec_txt, (540, y_pos + 18))

            t_desc = self.font_main.render(tier.description, True, TEXT_WHITE)
            self.screen.blit(t_desc, (50, y_pos + 50))

            t_info = f"Stages: {len(tier.stages_enemy_lineups)} Battles  |  Entry Fee: {tier.entry_fee}g  |  Rewards: {tier.gold_reward}g + {tier.pack_reward_count} Pack(s)"
            info_txt = self.font_bold.render(t_info, True, TEXT_GREEN)
            self.screen.blit(info_txt, (50, y_pos + 85))

            enter_btn = Button(pygame.Rect(760, y_pos + 30, 200, 40), f"Enter Dungeon ({tier.entry_fee}g)", (39, 174, 96))
            enter_btn.draw(self.screen, self.font_bold, enabled=(self.collection.gold >= tier.entry_fee))

            y_pos += 160

    def _render_tournament_deck_dropdown(self):
        """Dropdown panel overlay for selecting active tournament deck!"""
        d_box = pygame.Rect(210, 132, 380, 220)
        pygame.draw.rect(self.screen, PANEL_BG, d_box, border_radius=8)
        pygame.draw.rect(self.screen, TEXT_GOLD, d_box, 2, border_radius=8)

        hdr_txt = self.font_small.render("SELECT ACTIVE TOURNAMENT DECK (Scroll Mouse):", True, TEXT_GOLD)
        self.screen.blit(hdr_txt, (220, 140))

        s_decks = list(self.collection.saved_decks.items())[self.tourn_deck_scroll_offset : self.tourn_deck_scroll_offset + 5]
        y_item = 168
        for s_name, s_ids in s_decks:
            is_cur = (s_name == self.selected_tournament_deck_name)
            is_v, _ = validate_deck(s_ids, self.collection)
            col = (39, 174, 96) if is_cur else (52, 73, 94)

            item_rect = pygame.Rect(215, y_item, 370, 32)
            pygame.draw.rect(self.screen, col, item_rect, border_radius=4)
            if is_cur:
                pygame.draw.rect(self.screen, TEXT_GOLD, item_rect, 2, border_radius=4)

            v_txt_str = f"{s_name} ({len(s_ids)}/15)" + (" [VALID]" if is_v else " [INVALID]")
            st_txt = self.font_bold.render(v_txt_str, True, TEXT_WHITE)
            self.screen.blit(st_txt, (225, y_item + 7))

            y_item += 36

        self._draw_scrollbar(self.screen, 578, 168, 175, self.tourn_deck_scroll_offset, len(self.collection.saved_decks), 5)

    def _draw_element_pills(self, surface: pygame.Surface, elements: Set[Element], x: int, y: int, compact: bool = False):
        if not elements:
            return
        curr_x = x
        pill_w = 34 if compact else 42
        step_w = 38 if compact else 46
        for elem in elements:
            col = ELEMENT_COLORS.get(elem.name, (100, 100, 100))
            tag_str = ELEMENT_ICONS.get(elem.name, elem.name[:4])

            pill_rect = pygame.Rect(curr_x, y, pill_w, 16)
            pygame.draw.rect(surface, col, pill_rect, border_radius=4)

            tag_txt = self.font_small.render(tag_str, True, (20, 20, 20))
            surface.blit(tag_txt, (curr_x + 2, y + 1))
            curr_x += step_w

    def _draw_multiline_text(self, surface: pygame.Surface, text: str, font: pygame.font.Font, color: tuple, rect: pygame.Rect, line_spacing: int = 4) -> int:
        """Helper to render word-wrapped multi-line text cleanly inside bounding rect!"""
        words = text.split(' ')
        lines = []
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word])
            if font.size(test_line)[0] <= rect.width:
                current_line.append(word)
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))

        y = rect.y
        for line in lines:
            if y + font.get_height() > rect.y + rect.height:
                break
            txt_sf = font.render(line, True, color)
            surface.blit(txt_sf, (rect.x, y))
            y += font.get_height() + line_spacing
        return y

    def _fit_text_to_width(self, font: pygame.font.Font, text: str, max_width: int) -> pygame.Surface:
        """Renders text cleanly fitted inside max_width, truncating with ellipsis if needed!"""
        if font.size(text)[0] <= max_width:
            return font.render(text, True, TEXT_WHITE)
        truncated = text
        while len(truncated) > 3 and font.size(truncated + "...")[0] > max_width:
            truncated = truncated[:-1]
        return font.render(truncated + "...", True, TEXT_WHITE)

    def _render_deck_builder_screen(self):
        is_valid, val_msg = validate_deck(self.collection.active_deck_ids, self.collection)
        status_col = TEXT_GREEN if is_valid else (231, 76, 60)

        lbl = self.font_title.render(f"{TARGET_DECK_SIZE}-CARD DECK BUILDER", True, TEXT_WHITE)
        self.screen.blit(lbl, (30, 105))

        val_txt = self.font_bold.render(f"Deck Status: ({len(self.collection.active_deck_ids)}/{TARGET_DECK_SIZE} Cards) - {val_msg}", True, status_col)
        self.screen.blit(val_txt, (260, 110))

        # Dropdown Selector Button to Load Saved Decks
        load_dd_btn = pygame.Rect(535, 105, 460, 28)
        pygame.draw.rect(self.screen, (45, 52, 75), load_dd_btn, border_radius=4)
        pygame.draw.rect(self.screen, TEXT_GOLD, load_dd_btn, 1, border_radius=4)

        dd_label = f"Load / Manage Saved Decks ({len(self.collection.saved_decks)} Decks Saved)  [Click to Open List v]"
        dd_txt = self.font_bold.render(dd_label, True, TEXT_WHITE)
        self.screen.blit(dd_txt, (545, 110))

        # Left Panel: Collection Library (Scrollable 8 items)
        left_rect = pygame.Rect(20, 140, 490, 365)
        pygame.draw.rect(self.screen, PANEL_BG, left_rect, border_radius=8)

        total_lib_count = len(CARD_LIBRARY)
        lbl_lib = self.font_bold.render(f"OWNED COLLECTION ({total_lib_count} Cards - Hover to Inspect Text):", True, TEXT_MUTED)
        self.screen.blit(lbl_lib, (35, 150))

        lib_items = list(CARD_LIBRARY.items())[self.lib_scroll_offset : self.lib_scroll_offset + 8]
        y_item = 178
        for cid, tmpl in lib_items:
            owned = self.collection.owned_counts.get(cid, 0)
            deck_count = self.collection.active_deck_ids.count(cid)
            rarity_col = RARITY_COLORS[tmpl.rarity.name]

            is_inspected = (self.inspected_card_template and self.inspected_card_template.id == cid)
            if is_inspected:
                bg_item_rect = pygame.Rect(30, y_item, 460, 36)
                pygame.draw.rect(self.screen, (45, 55, 80), bg_item_rect, border_radius=4)
                pygame.draw.rect(self.screen, TEXT_GOLD, bg_item_rect, 1, border_radius=4)

            r_rect = pygame.Rect(35, y_item + 5, 65, 20)
            pygame.draw.rect(self.screen, rarity_col, r_rect, border_radius=4)
            r_txt = self.font_small.render(tmpl.rarity.name, True, (20, 20, 20))
            self.screen.blit(r_txt, (38, y_item + 7))

            name_sf = self._fit_text_to_width(self.font_bold, tmpl.name, 125)
            self.screen.blit(name_sf, (106, y_item + 7))

            self._draw_element_pills(self.screen, tmpl.elements, 236, y_item + 7, compact=True)

            owned_str = "Unlimited" if tmpl.rarity == Rarity.BASIC else f"Owned: {owned}"
            owned_txt = self.font_small.render(f"{owned_str} (In Deck: {deck_count})", True, TEXT_MUTED)
            self.screen.blit(owned_txt, (355, y_item + 9))

            max_cap = get_max_owned_capacity(tmpl.rarity)
            can_add = (len(self.collection.active_deck_ids) < TARGET_DECK_SIZE) and (deck_count < max_cap) and (tmpl.rarity == Rarity.BASIC or deck_count < owned)

            add_btn = Button(pygame.Rect(455, y_item + 5, 30, 24), "+", (39, 174, 96))
            add_btn.draw(self.screen, self.font_bold, enabled=can_add)

            y_item += 40

        # Draw Scrollbar Indicator for Left Collection Library
        self._draw_scrollbar(self.screen, 498, 178, 315, self.lib_scroll_offset, total_lib_count, 8)

        # Right Panel: Active Deck List (Scrollable 7 items)
        right_rect = pygame.Rect(520, 140, 484, 365)
        pygame.draw.rect(self.screen, PANEL_BG, right_rect, border_radius=8)

        # Deck Name Input & Controls (+ New Deck, Save, Delete)
        input_rect = pygame.Rect(535, 150, 175, 30)
        inp_col = (52, 152, 219) if self.is_editing_deck_name else (45, 52, 75)
        pygame.draw.rect(self.screen, inp_col, input_rect, border_radius=4)
        pygame.draw.rect(self.screen, TEXT_GOLD, input_rect, 1, border_radius=4)

        inp_txt = self.font_bold.render(f"Name: {self.deck_name_input}", True, TEXT_WHITE)
        self.screen.blit(inp_txt, (542, 156))

        self.btn_new_deck.rect.x = 720
        self.btn_new_deck.rect.y = 150
        self.btn_new_deck.draw(self.screen, self.font_bold, enabled=True)

        self.btn_save_deck.rect.x = 825
        self.btn_save_deck.rect.y = 150
        self.btn_save_deck.draw(self.screen, self.font_bold, enabled=is_valid)

        self.btn_delete_deck.rect.x = 918
        self.btn_delete_deck.rect.y = 150
        self.btn_delete_deck.draw(self.screen, self.font_bold, enabled=True)

        d_counts: Dict[str, int] = {}
        unique_deck_ids = []
        for cid in self.collection.active_deck_ids:
            if cid not in unique_deck_ids:
                unique_deck_ids.append(cid)
            d_counts[cid] = d_counts.get(cid, 0) + 1

        lbl_deck = self.font_small.render("GROUPED DECK CARDS (Hover to Inspect Text):", True, TEXT_GOLD)
        self.screen.blit(lbl_deck, (535, 190))

        visible_deck_ids = unique_deck_ids[self.deck_scroll_offset : self.deck_scroll_offset + 7]
        y_deck = 210
        for cid in visible_deck_ids:
            tmpl = CARD_LIBRARY.get(cid)
            if not tmpl:
                continue

            is_inspected = (self.inspected_card_template and self.inspected_card_template.id == cid)
            if is_inspected:
                bg_item_rect = pygame.Rect(530, y_deck, 455, 36)
                pygame.draw.rect(self.screen, (45, 55, 80), bg_item_rect, border_radius=4)
                pygame.draw.rect(self.screen, TEXT_GOLD, bg_item_rect, 1, border_radius=4)

            r_col = RARITY_COLORS[tmpl.rarity.name]
            pygame.draw.circle(self.screen, r_col, (538, y_deck + 14), 6)

            name_sf = self._fit_text_to_width(self.font_bold, tmpl.name, 120)
            self.screen.blit(name_sf, (548, y_deck + 6))

            self._draw_element_pills(self.screen, tmpl.elements, 672, y_deck + 6, compact=True)

            qty_in_deck = d_counts[cid]
            qty_txt = self.font_title.render(f"x{qty_in_deck}", True, TEXT_GOLD)
            self.screen.blit(qty_txt, (785, y_deck + 2))

            max_cap = "inf" if tmpl.rarity == Rarity.BASIC else str(get_max_owned_capacity(tmpl.rarity))
            cap_txt = self.font_small.render(f"({qty_in_deck}/{max_cap} {tmpl.rarity.name[:3]})", True, TEXT_MUTED)
            self.screen.blit(cap_txt, (825, y_deck + 8))

            minus_btn = Button(pygame.Rect(915, y_deck + 4, 28, 24), "-", (192, 57, 43))
            minus_btn.draw(self.screen, self.font_bold, enabled=True)

            owned = self.collection.owned_counts.get(cid, 0)
            max_limit = get_max_owned_capacity(tmpl.rarity)
            can_add_more = (len(self.collection.active_deck_ids) < TARGET_DECK_SIZE) and (qty_in_deck < max_limit) and (tmpl.rarity == Rarity.BASIC or qty_in_deck < owned)

            plus_btn = Button(pygame.Rect(950, y_deck + 4, 28, 24), "+", (39, 174, 96))
            plus_btn.draw(self.screen, self.font_bold, enabled=can_add_more)

            y_deck += 40

        # Draw Scrollbar Indicator for Right Active Deck List
        self._draw_scrollbar(self.screen, 988, 210, 280, self.deck_scroll_offset, len(unique_deck_ids), 7)

        # Bottom Inspector Panel across screen!
        if self.inspected_card_template:
            insp_rect = pygame.Rect(20, 515, WINDOW_WIDTH - 40, 185)
            self._render_card_inspection_panel(self.screen, self.inspected_card_template, insp_rect)

    def _render_builder_deck_dropdown(self):
        """Dropdown panel overlay for loading and managing saved decks in Deck Builder!"""
        d_box = pygame.Rect(535, 138, 440, 230)
        pygame.draw.rect(self.screen, PANEL_BG, d_box, border_radius=8)
        pygame.draw.rect(self.screen, TEXT_GOLD, d_box, 2, border_radius=8)

        hdr_txt = self.font_small.render("SAVED DECKS CATALOG (Load or Delete - Scroll Mouse):", True, TEXT_GOLD)
        self.screen.blit(hdr_txt, (545, 148))

        s_items = list(self.collection.saved_decks.items())[self.builder_deck_scroll_offset : self.builder_deck_scroll_offset + 5]
        y_item = 175
        for s_name, s_ids in s_items:
            is_cur = (s_name == self.deck_name_input)
            is_v, _ = validate_deck(s_ids, self.collection)
            col = (142, 68, 173) if is_cur else (52, 73, 94)

            item_rect = pygame.Rect(545, y_item, 285, 30)
            pygame.draw.rect(self.screen, col, item_rect, border_radius=4)
            if is_cur:
                pygame.draw.rect(self.screen, TEXT_GOLD, item_rect, 2, border_radius=4)

            v_txt_str = f"{s_name} ({len(s_ids)}/15)" + (" [VALID]" if is_v else " [INVALID]")
            st_txt = self.font_bold.render(v_txt_str, True, TEXT_WHITE)
            self.screen.blit(st_txt, (552, y_item + 6))

            load_btn = Button(pygame.Rect(840, y_item + 2, 60, 26), "Load", (39, 174, 96))
            del_btn = Button(pygame.Rect(908, y_item + 2, 60, 26), "Delete", (192, 57, 43))

            load_btn.draw(self.screen, self.font_bold, enabled=True)
            del_btn.draw(self.screen, self.font_bold, enabled=True)

            y_item += 36

        self._draw_scrollbar(self.screen, 970, 175, 175, self.builder_deck_scroll_offset, len(self.collection.saved_decks), 5)

    def _render_shop_screen(self):
        lbl = self.font_title.render("CARD PACK STORE & MARKETPLACE", True, TEXT_WHITE)
        self.screen.blit(lbl, (30, 105))

        pack_panel = pygame.Rect(20, 135, WINDOW_WIDTH - 40, 80)
        pygame.draw.rect(self.screen, PANEL_BG, pack_panel, border_radius=8)

        p_txt = self.font_title.render(f"5-CARD BOOSTER PACKS (Unopened Inventory: {self.collection.unopened_packs_count})", True, TEXT_GOLD)
        self.screen.blit(p_txt, (40, 148))

        p_desc = self.font_small.render("Contains 3 Commons + 1 Uncommon + 1 Slot (80% Uncommon / 20% Rare!). Cost: 100 Gold.", True, TEXT_WHITE)
        self.screen.blit(p_desc, (40, 182))

        self.btn_open_unopened.rect.x = 520
        self.btn_open_unopened.rect.y = 152
        self.btn_open_unopened.draw(self.screen, self.font_bold, enabled=(self.collection.unopened_packs_count > 0))

        self.btn_buy_pack.rect.x = 760
        self.btn_buy_pack.rect.y = 152
        self.btn_buy_pack.draw(self.screen, self.font_bold, enabled=(self.collection.gold >= PACK_COST))

        # Left Marketplace Panel
        mkt_panel = pygame.Rect(20, 225, 490, 475)
        pygame.draw.rect(self.screen, PANEL_BG, mkt_panel, border_radius=8)

        non_basic_items = [item for item in CARD_LIBRARY.items() if item[1].rarity != Rarity.BASIC]
        total_shop_cards = len(non_basic_items)

        lbl_mkt = self.font_bold.render(f"SINGLE CARDS MARKETPLACE ({total_shop_cards} Cards - Hover to Inspect):", True, TEXT_MUTED)
        self.screen.blit(lbl_mkt, (35, 235))

        visible_shop_items = non_basic_items[self.shop_scroll_offset : self.shop_scroll_offset + 10]

        y_shop = 265
        for cid, tmpl in visible_shop_items:
            owned = self.collection.owned_counts.get(cid, 0)
            max_cap = get_max_owned_capacity(tmpl.rarity)
            r_col = RARITY_COLORS[tmpl.rarity.name]

            is_inspected = (self.inspected_card_template and self.inspected_card_template.id == cid)
            if is_inspected:
                bg_item_rect = pygame.Rect(30, y_shop, 470, 38)
                pygame.draw.rect(self.screen, (45, 55, 80), bg_item_rect, border_radius=4)
                pygame.draw.rect(self.screen, TEXT_GOLD, bg_item_rect, 1, border_radius=4)

            r_rect = pygame.Rect(35, y_shop + 4, 75, 22)
            pygame.draw.rect(self.screen, r_col, r_rect, border_radius=4)
            r_txt = self.font_small.render(tmpl.rarity.name, True, (20, 20, 20))
            self.screen.blit(r_txt, (42, y_shop + 7))

            name_txt = self.font_bold.render(tmpl.name, True, TEXT_WHITE)
            self.screen.blit(name_txt, (120, y_shop + 6))

            self._draw_element_pills(self.screen, tmpl.elements, 255, y_shop + 6)

            can_buy_single = (self.collection.gold >= tmpl.buy_price) and (owned < max_cap)
            buy_btn = Button(pygame.Rect(390, y_shop + 4, 55, 26), "Buy", (39, 174, 96))
            sell_btn = Button(pygame.Rect(450, y_shop + 4, 55, 26), "Sell", (192, 57, 43))

            buy_btn.draw(self.screen, self.font_bold, enabled=can_buy_single)
            sell_btn.draw(self.screen, self.font_bold, enabled=(owned > 0))

            y_shop += 42

        # Draw Scrollbar Indicator for Shop Single Cards Marketplace
        self._draw_scrollbar(self.screen, 498, 265, 410, self.shop_scroll_offset, total_shop_cards, 10)

        # Right Shop Inspection Panel!
        if self.inspected_card_template:
            shop_insp_rect = pygame.Rect(520, 225, 484, 475)
            self._render_card_inspection_panel(self.screen, self.inspected_card_template, shop_insp_rect)

        if self.revealed_pack_cards:
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            overlay.fill((10, 12, 18, 230))
            self.screen.blit(overlay, (0, 0))

            modal_rect = pygame.Rect(80, 100, WINDOW_WIDTH - 160, 500)
            pygame.draw.rect(self.screen, PANEL_BG, modal_rect, border_radius=12)
            pygame.draw.rect(self.screen, TEXT_GOLD, modal_rect, 3, border_radius=12)

            m_title = self.font_title.render("CARD PACK REVEAL! YOU OPENED:", True, TEXT_GOLD)
            self.screen.blit(m_title, (WINDOW_WIDTH // 2 - m_title.get_width() // 2, 125))

            x_card = 120
            for tmpl in self.revealed_pack_cards:
                c_rect = pygame.Rect(x_card, 180, 140, 240)
                r_col = RARITY_COLORS[tmpl.rarity.name]

                pygame.draw.rect(self.screen, (35, 42, 60), c_rect, border_radius=8)
                pygame.draw.rect(self.screen, r_col, c_rect, 3, border_radius=8)

                rb_rect = pygame.Rect(x_card + 10, 195, 120, 22)
                pygame.draw.rect(self.screen, r_col, rb_rect, border_radius=4)
                rb_txt = self.font_small.render(tmpl.rarity.name, True, (20, 20, 20))
                self.screen.blit(rb_txt, (x_card + 20, 198))

                name_txt = self.font_bold.render(tmpl.name, True, TEXT_WHITE)
                self.screen.blit(name_txt, (x_card + 10, 230))

                top_lbl = self.font_small.render(f"Top: {tmpl.top_type.upper()}", True, TEXT_GOLD)
                self.screen.blit(top_lbl, (x_card + 10, 290))

                bot_lbl = self.font_small.render(f"Bot: {tmpl.bottom_type.upper()}", True, TEXT_MUTED)
                self.screen.blit(bot_lbl, (x_card + 10, 320))

                max_c = get_max_owned_capacity(tmpl.rarity)
                if self.collection.owned_counts.get(tmpl.id, 0) >= max_c:
                    s_rect = pygame.Rect(x_card + 5, 365, 130, 22)
                    pygame.draw.rect(self.screen, (230, 126, 34), s_rect, border_radius=4)
                    s_txt = self.font_small.render(f"Auto-Sold (+{tmpl.sell_price}g)", True, (255, 255, 255))
                    self.screen.blit(s_txt, (x_card + 10, 368))

                x_card += 155

            self.btn_close_pack.draw(self.screen, self.font_bold)

    def _render_combat_screen(self):
        if not self.game:
            lbl = self.font_title.render("No active match! Enter a Tournament to fight.", True, TEXT_WHITE)
            self.screen.blit(lbl, (WINDOW_WIDTH // 2 - lbl.get_width() // 2, 300))
            return

        hp_str = f"Player HP: {self.game.player.hp}/{self.game.player.max_hp}  |  Block: {self.game.player.block}"
        hp_txt = self.font_bold.render(hp_str, True, TEXT_WHITE)
        self.screen.blit(hp_txt, (35, 105))

        energy_str = f"Energy: {self.game.player.energy}"
        energy_txt = self.font_title.render(energy_str, True, TEXT_GOLD)
        self.screen.blit(energy_txt, (820, 100))

        enemy_panel = pygame.Rect(20, 130, WINDOW_WIDTH - 40, 160)
        pygame.draw.rect(self.screen, PANEL_BG, enemy_panel, border_radius=8)

        x_enemy = 35
        for i, enemy in enumerate(self.game.enemies):
            card_rect = pygame.Rect(x_enemy, 142, 160, 136)
            is_active = (self.active_actor == enemy)
            color = (230, 126, 34) if is_active else ((192, 57, 43) if i == 0 else (52, 73, 94))

            pygame.draw.rect(self.screen, color, card_rect, border_radius=6)
            if is_active:
                pygame.draw.rect(self.screen, TEXT_GOLD, card_rect, 3, border_radius=6)

            idx_lbl = self.font_small.render(f"Slot [{i}]" + (" (CLOSEST)" if i==0 else ""), True, TEXT_GOLD)
            self.screen.blit(idx_lbl, (x_enemy + 10, 148))

            name_lbl = self.font_bold.render(enemy.name, True, TEXT_WHITE)
            self.screen.blit(name_lbl, (x_enemy + 10, 166))

            hp_lbl = self.font_main.render(f"HP: {enemy.hp}/{enemy.max_hp}", True, TEXT_WHITE)
            self.screen.blit(hp_lbl, (x_enemy + 10, 188))

            intent_lbl = self.font_bold.render(f"Intent: {enemy.current_intent.get_summary()}", True, TEXT_GOLD)
            self.screen.blit(intent_lbl, (x_enemy + 10, 225))

            x_enemy += 175

        hand_cards = self.game.hand.cards if self.game else []
        lbl_hand = self.font_bold.render(f"YOUR HAND ({len(hand_cards)} Cards - Autoplay Left -> Right on End Turn)", True, TEXT_MUTED)
        self.screen.blit(lbl_hand, (40, 300))

        swarm_bonuses, swarm_groups = compute_hand_swarm_bonuses(hand_cards)
        elemental_previews = compute_hand_elemental_previews(hand_cards)

        for i, w in enumerate(self.card_widgets):
            if self.is_autoplay_animating:
                w.is_selected = (self.active_actor == w.card)
            else:
                w.is_selected = (i == self.selected_index)

            prev_card = hand_cards[i-1] if (i > 0 and i < len(hand_cards)) else None
            prev_s_bonus = swarm_bonuses.get(prev_card, 0) if prev_card else 0
            s_bonus = swarm_bonuses.get(w.card, 0)
            s_group = swarm_groups.get(w.card, 1)

            card_prev = elemental_previews.get(w.card, {})
            itag = card_prev.get("tag")
            icolor = card_prev.get("color")
            e_bonus = card_prev.get("elec_bonus", 0)
            f_bonus = card_prev.get("fire_bonus", 0)

            w.draw(self.screen, self.font_bold, self.font_small, 
                   prev_card=prev_card, 
                   swarm_bonus=s_bonus, 
                   swarm_group_size=s_group, 
                   prev_swarm_bonus=prev_s_bonus,
                   elec_bonus=e_bonus,
                   fire_bonus=f_bonus,
                   water_growth=card_prev.get("water_growth", 0),
                   interaction_tag=itag,
                   interaction_color=icolor)

        has_selection = (self.selected_index is not None) and (not self.is_autoplay_animating)
        self.btn_flip.draw(self.screen, self.font_bold, enabled=has_selection)
        self.btn_move_left.draw(self.screen, self.font_bold, enabled=has_selection and self.selected_index > 0)
        self.btn_move_right.draw(self.screen, self.font_bold, enabled=has_selection and self.selected_index < len(self.card_widgets) - 1)
        self.btn_end_turn.draw(self.screen, self.font_bold, enabled=not self.is_autoplay_animating)

        pygame.draw.rect(self.screen, PANEL_BG, self.log_panel_rect, border_radius=8)
        log_hdr = self.font_small.render("ACTION LOG (Scroll with Mouse Wheel):", True, TEXT_MUTED)
        self.screen.blit(log_hdr, (505, 621))

        visible_logs = self.log_history[self.log_scroll_offset : self.log_scroll_offset + 4]
        log_y = 638
        for l_line in visible_logs:
            col = TEXT_GOLD if "Playing" in l_line or "Enemy" in l_line or "AUTOPLAY" in l_line else TEXT_WHITE
            log_txt = self.font_small.render(l_line, True, col)
            self.screen.blit(log_txt, (505, log_y))
            log_y += 16

        # Draw Scrollbar Indicator for Combat Action Log
        self._draw_scrollbar(self.screen, 995, 638, 60, self.log_scroll_offset, len(self.log_history), 4)

# ---------------------------------------------------------
# Application Entry Point
# ---------------------------------------------------------

if __name__ == "__main__":
    app = FlipCardApp()
    app.run()
