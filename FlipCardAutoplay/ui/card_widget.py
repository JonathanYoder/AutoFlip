from __future__ import annotations
import math
import pygame
from typing import Optional, Tuple
from models import Card, CardFace, Element, EffectType
from ui.theme import (
    CARD_WIDTH, CARD_HEIGHT, CARD_CORNER_RADIUS,
    CARD_BG_TOP, CARD_BG_BOTTOM, CARD_BORDER, CARD_SELECTED_BORDER, CARD_HOVER_BORDER,
    TEXT_WHITE, TEXT_MUTED, TEXT_GOLD, TEXT_GREEN, ELEMENT_COLORS, ELEMENT_ICONS
)

class CardWidget:
    def __init__(self, card: Card, x: float = 0, y: float = 0):
        self.card = card
        self.x = x
        self.y = y
        self.target_x = x
        self.target_y = y
        self.is_hovered = False
        self.is_selected = False

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), CARD_WIDTH, CARD_HEIGHT)

    def draw(self, surface: pygame.Surface, font_bold: pygame.font.Font, font_small: pygame.font.Font, 
             prev_card: Optional[Card] = None, 
             swarm_bonus: int = 0, 
             swarm_group_size: int = 1, 
             prev_swarm_bonus: int = 0,
             elec_bonus: int = 0,
             fire_bonus: int = 0,
             water_growth: int = 0,
             interaction_tag: Optional[str] = None,
             interaction_color: Optional[Tuple[int, int, int]] = None):

        x, y = int(self.x), int(self.y)
        rect = self.rect

        # 1. Card Base Backgrounds (Top half / Bottom half)
        top_rect = pygame.Rect(x, y, CARD_WIDTH, CARD_HEIGHT // 2)
        bot_rect = pygame.Rect(x, y + CARD_HEIGHT // 2, CARD_WIDTH, CARD_HEIGHT // 2)

        pygame.draw.rect(surface, CARD_BG_TOP, top_rect, border_top_left_radius=CARD_CORNER_RADIUS, border_top_right_radius=CARD_CORNER_RADIUS)
        pygame.draw.rect(surface, CARD_BG_BOTTOM, bot_rect, border_bottom_left_radius=CARD_CORNER_RADIUS, border_bottom_right_radius=CARD_CORNER_RADIUS)

        # Divider Line
        pygame.draw.line(surface, CARD_BORDER, (x + 8, y + CARD_HEIGHT // 2), (x + CARD_WIDTH - 8, y + CARD_HEIGHT // 2), 2)

        # 2. Border highlighting (Selected / Hovered / Normal)
        border_color = CARD_BORDER
        border_width = 2
        if self.is_selected:
            border_color = CARD_SELECTED_BORDER
            border_width = 4
        elif self.is_hovered:
            border_color = CARD_HOVER_BORDER
            border_width = 3

        pygame.draw.rect(surface, border_color, rect, border_width, border_radius=CARD_CORNER_RADIUS)

        # 3. Top Face Rendering (Primary / Active)
        top_face = self.card.top
        self._draw_face_info(surface, top_face, x, y + 10, font_bold, font_small, is_active=True, 
                             swarm_bonus=swarm_bonus, elec_bonus=elec_bonus, fire_bonus=fire_bonus, water_growth=water_growth)

        # 4. Bottom Face Rendering (Secondary / Inactive)
        bot_face = self.card.bottom
        self._draw_face_info(surface, bot_face, x, y + CARD_HEIGHT // 2 + 10, font_bold, font_small, is_active=False, 
                             swarm_bonus=0, elec_bonus=0, fire_bonus=0, water_growth=0)

        # 5. Element Badges Header
        if self.card.elements:
            badge_x = x + 6
            badge_y = y + 4
            for elem in self.card.elements:
                color = ELEMENT_COLORS.get(elem.name, (100, 100, 100))
                tag_str = ELEMENT_ICONS.get(elem.name, elem.name[:4])
                
                badge_rect = pygame.Rect(badge_x, badge_y, 38, 14)
                pygame.draw.rect(surface, color, badge_rect, border_radius=3)
                
                tag_txt = font_small.render(tag_str, True, (20, 20, 20))
                surface.blit(tag_txt, (badge_x + 3, badge_y + 1))
                badge_x += 42

        # 6. Metal Heat Bonus Badge
        total_metal_bonus = self.card.metal_bonus + elec_bonus + fire_bonus
        if total_metal_bonus > 0:
            bonus_str = f"+{total_metal_bonus}"
            bonus_txt = font_bold.render(bonus_str, True, TEXT_GOLD)
            surface.blit(bonus_txt, (x + CARD_WIDTH - bonus_txt.get_width() - 8, y + 6))

        # 7. Real-Time Interaction Preview Tag at Bottom Bar
        tag_box = pygame.Rect(x + 4, y + CARD_HEIGHT - 22, CARD_WIDTH - 8, 18)

        if interaction_tag and interaction_color:
            pygame.draw.rect(surface, interaction_color, tag_box, border_radius=4)
            t_col = (20, 20, 20) if (interaction_color[0] > 180 and interaction_color[1] > 180) else (255, 255, 255)
            tag_txt = font_small.render(interaction_tag, True, t_col)
            surface.blit(tag_txt, (x + 6, y + CARD_HEIGHT - 20))

        elif Element.ECHO in self.card.elements:
            if prev_card:
                prev_face = prev_card.top
                prev_val = prev_face.value + prev_card.get_growth(prev_face) + prev_card.metal_bonus + prev_swarm_bonus
                echo_val = math.ceil(prev_val / 3.0)
                is_fire = (Element.FIRE in prev_card.elements)
                immune_str = " (FireImmune)" if is_fire else ""
                echo_str = f"Echo: +{echo_val} {prev_face.effect_type.name[:3]}{immune_str}"
            else:
                echo_str = "Echo: (No Prev)"

            pygame.draw.rect(surface, (52, 231, 228), tag_box, border_radius=4)
            echo_txt = font_small.render(echo_str, True, (20, 20, 20))
            surface.blit(echo_txt, (x + 6, y + CARD_HEIGHT - 20))

        elif Element.SWARM in self.card.elements:
            sw_str = f"Swarm: +{swarm_bonus} (G:{swarm_group_size})"
            sw_col = (155, 89, 182) if swarm_bonus > 0 else (100, 110, 140)
            pygame.draw.rect(surface, sw_col, tag_box, border_radius=4)
            sw_txt = font_small.render(sw_str, True, (255, 255, 255))
            surface.blit(sw_txt, (x + 6, y + CARD_HEIGHT - 20))

    def _draw_face_info(self, surface: pygame.Surface, face: CardFace, x: int, y: int, 
                        font_bold: pygame.font.Font, font_small: pygame.font.Font, is_active: bool, 
                        swarm_bonus: int = 0, elec_bonus: int = 0, fire_bonus: int = 0, water_growth: int = 0):
        tag_label = "ACTIVE TOP" if is_active else "BOTTOM"
        tag_color = TEXT_GOLD if is_active else TEXT_MUTED
        tag_txt = font_small.render(tag_label, True, tag_color)
        surface.blit(tag_txt, (x + 8, y))

        name_txt = font_bold.render(face.name, True, TEXT_WHITE)
        surface.blit(name_txt, (x + 8, y + 14))

        side_growth = self.card.get_growth(face)
        temp_metal = elec_bonus + fire_bonus
        temp_growth = water_growth if is_active else 0
        if face.effect_type in (EffectType.DAMAGE, EffectType.BLOCK):
            val = face.value + side_growth + temp_growth + self.card.metal_bonus + temp_metal + (swarm_bonus if is_active else 0)
        else:
            val = face.value
        
        eff_str = f"{face.effect_type.name}: {val}"
        eff_txt = font_small.render(eff_str, True, TEXT_WHITE)
        surface.blit(eff_txt, (x + 8, y + 36))

        total_growth_display = side_growth + temp_growth
        if total_growth_display > 0:
            growth_str = f"+{total_growth_display} Growth"
            growth_txt = font_bold.render(growth_str, True, TEXT_GREEN)
            surface.blit(growth_txt, (x + CARD_WIDTH - growth_txt.get_width() - 8, y + 36))
        elif is_active and swarm_bonus > 0:
            sw_str = f"+{swarm_bonus} Swarm"
            sw_txt = font_bold.render(sw_str, True, (155, 89, 182))
            surface.blit(sw_txt, (x + CARD_WIDTH - sw_txt.get_width() - 8, y + 36))
        elif temp_metal > 0:
            m_str = f"+{temp_metal} Boost"
            m_txt = font_bold.render(m_str, True, TEXT_GOLD)
            surface.blit(m_txt, (x + CARD_WIDTH - m_txt.get_width() - 8, y + 36))

        tgt_str = f"Target: {face.target_type.name}"
        tgt_txt = font_small.render(tgt_str, True, TEXT_MUTED)
        surface.blit(tgt_txt, (x + 8, y + 52))
