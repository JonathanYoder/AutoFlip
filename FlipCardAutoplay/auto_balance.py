from __future__ import annotations
import math
import copy
from typing import List, Dict, Tuple, Set, Optional

from models import CardFace, EffectType, TargetType, Element
from sim_balance import HeadlessSimulator, SmartHeuristicBot
from templates import CardFactory, PREDEFINED_FACES

# ---------------------------------------------------------
# Elemental Design Contracts & Min/Max Stat Boundaries
# ---------------------------------------------------------

FACE_BOUNDARIES = {
    # Electricity: Free action + metal conduction -> MUST be lower than normal base stats
    "spark": (2, 4),
    "zap": (2, 4),
    "jolt_defend": (2, 4),
    
    # Stone: Heavy action (2 enemy steps) -> MUST be 2x-3x higher than normal base stats
    "boulder": (14, 20),
    "fortress": (10, 16),
    
    # Echo: Replays previous card at 1/3 power -> low base stats
    "echo_strike": (1, 3),
    "echo_defend": (1, 3),

    # Swarm: Base stats standard 5-6, scales with contiguous group
    "swarm_strike": (4, 8),
    "swarm_defend": (4, 7),

    # Standard cards
    "strike": (4, 8),
    "defend": (4, 8),
    "sweep": (3, 6),
    "snipe": (8, 12),
    "panic_defend": (8, 12)
}

class ConstrainedAutoBalancer:
    """Automated Card Balancing Engine with Elemental Design Contracts:
       - Enforces strict Min/Max stat boundaries per elemental card category.
       - Accurately accounts for Free Action tempo bonuses (Electricity) and Heavy Action penalties (Stone).
    """

    def __init__(self, target_tolerance: float = 1.2, max_iterations: int = 10):
        self.target_tolerance = target_tolerance
        self.max_iterations = max_iterations

    def run_auto_balance(self, num_battles_per_iter: int = 500):
        print("="*85)
        print("   CONSTRAINED AUTOMATED CARD STATS BALANCER & EQUILIBRIUM SOLVER")
        print("="*85)
        print(f"Goal: Balance Net Board Value (+/- {self.target_tolerance} pts) while respecting Elemental Stat Boundaries!")
        print(f"Running up to {self.max_iterations} iterations with {num_battles_per_iter} battles per pass...\n")

        # Reset templates to initial baseline definitions
        PREDEFINED_FACES["spark"].value = 4
        PREDEFINED_FACES["zap"].value = 3
        PREDEFINED_FACES["jolt_defend"].value = 3
        PREDEFINED_FACES["boulder"].value = 15
        PREDEFINED_FACES["fortress"].value = 12
        PREDEFINED_FACES["echo_strike"].value = 2
        PREDEFINED_FACES["echo_defend"].value = 1
        PREDEFINED_FACES["strike"].value = 6
        PREDEFINED_FACES["defend"].value = 5
        PREDEFINED_FACES["panic_defend"].value = 10
        PREDEFINED_FACES["sweep"].value = 4
        PREDEFINED_FACES["snipe"].value = 10
        PREDEFINED_FACES["swarm_strike"].value = 6
        PREDEFINED_FACES["swarm_defend"].value = 5

        initial_values = {k: f.value for k, f in PREDEFINED_FACES.items()}

        deck_template = [
            ("boulder", "fortress", {Element.STONE}),
            ("echo_strike", "echo_defend", {Element.ECHO}),
            ("spark", "jolt_defend", {Element.ELECTRICITY}),
            ("strike", "panic_defend", {Element.METAL}),
            ("swarm_strike", "swarm_defend", {Element.SWARM}),
            ("swarm_strike", "swarm_defend", {Element.SWARM}),
            ("strike", "defend", {Element.FIRE}),
            ("defend", "sweep", {Element.VINE}),
            ("defend", "strike", {Element.WATER}),
            ("sweep", "snipe", None)
        ]

        for iteration in range(1, self.max_iterations + 1):
            print(f"\n" + "-"*85)
            print(f"  >>> ITERATION {iteration} / {self.max_iterations}")
            print("-" * 85)

            # Run Simulation Pass
            sim = HeadlessSimulator(deck_template)
            summary = sim.run_batch(num_battles=num_battles_per_iter)

            # Calculate Deck Average Net Board Value
            card_impacts = {}
            for card_id, telem in sim.telemetry.items():
                card_impacts[card_id] = telem.get_avg_net_board_impact_per_play()

            avg_deck_impact = sum(card_impacts.values()) / len(card_impacts) if card_impacts else 0.0
            
            # Print Iteration Table
            print(f"{'CARD IDENTIFIER':<26} | {'NET BOARD VAL':<13} | {'DEVIATION':<12} | {'ACTION'}")
            print("-" * 85)

            max_dev = 0.0
            adjustments_made = 0

            for card_id, val in card_impacts.items():
                dev = val - avg_deck_impact
                abs_dev = abs(dev)
                if abs_dev > max_dev:
                    max_dev = abs_dev

                top_key, bot_key = card_id.split("/")
                top_k = top_key.lower().replace(" ", "_")
                bot_k = bot_key.lower().replace(" ", "_")

                action_str = "BALANCED"

                if dev > self.target_tolerance:
                    # Overperforming -> Nerf top & bottom face values within boundary constraints
                    action_str = "NERF (-1)"
                    if top_k in PREDEFINED_FACES and top_k in FACE_BOUNDARIES:
                        min_v, max_v = FACE_BOUNDARIES[top_k]
                        if PREDEFINED_FACES[top_k].value > min_v:
                            PREDEFINED_FACES[top_k].value -= 1
                            adjustments_made += 1
                        else:
                            action_str = "AT MIN CAP"
                    if bot_k in PREDEFINED_FACES and bot_k in FACE_BOUNDARIES:
                        min_v, max_v = FACE_BOUNDARIES[bot_k]
                        if PREDEFINED_FACES[bot_k].value > min_v:
                            PREDEFINED_FACES[bot_k].value -= 1
                            adjustments_made += 1

                elif dev < -self.target_tolerance:
                    # Underperforming -> Buff top & bottom face values within boundary constraints
                    action_str = "BUFF (+1)"
                    if top_k in PREDEFINED_FACES and top_k in FACE_BOUNDARIES:
                        min_v, max_v = FACE_BOUNDARIES[top_k]
                        if PREDEFINED_FACES[top_k].value < max_v:
                            PREDEFINED_FACES[top_k].value += 1
                            adjustments_made += 1
                        else:
                            action_str = "AT MAX CAP"
                    if bot_k in PREDEFINED_FACES and bot_k in FACE_BOUNDARIES:
                        min_v, max_v = FACE_BOUNDARIES[bot_k]
                        if PREDEFINED_FACES[bot_k].value < max_v:
                            PREDEFINED_FACES[bot_k].value += 1
                            adjustments_made += 1

                print(f"{card_id:<26} | {val:<13.1f} | {dev:<+12.1f} | {action_str}")

            print(f"\nIteration {iteration} Summary: Average Net Value: {avg_deck_impact:.1f} | Max Deviation: {max_dev:.1f} pts")

            # Check Convergence
            if max_dev <= self.target_tolerance or adjustments_made == 0:
                print("\n" + "="*85)
                print(f" SUCCESS: CARDS BALANCED TO EQUILIBRIUM IN {iteration} ITERATIONS!")
                print("="*85)
                break

        # Output Final Balanced Stats
        print("\n" + "="*85)
        print("   FINAL CONSTRAINED BALANCED CARD STATS RECOMMENDATION")
        print("="*85)
        for face_key, f_face in PREDEFINED_FACES.items():
            orig_val = initial_values[face_key]
            min_v, max_v = FACE_BOUNDARIES.get(face_key, (1, 99))
            diff = f_face.value - orig_val
            diff_str = f"({diff:+d})" if diff != 0 else "(Unchanged)"
            print(f"  - Card Face '{face_key:<15}': Base Value = {f_face.value:<3} {diff_str} [Boundary: {min_v}-{max_v}]")

# ---------------------------------------------------------
# Entry Point
# ---------------------------------------------------------

if __name__ == "__main__":
    balancer = ConstrainedAutoBalancer(target_tolerance=1.2, max_iterations=6)
    balancer.run_auto_balance(num_battles_per_iter=500)
