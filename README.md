# FlipCard Autoplay: Elemental Dungeon Crawler

**FlipCard Autoplay** is a strategic roguelike deckbuilding auto-battler built with Python and Pygame. Players craft 15-card decks of dual-faced elemental cards, manipulate their hand during a tactical preparation phase, and trigger automated turn resolutions against lethal dungeon encounters.

---

## 🌟 Key Features

- **Dual-Faced Flip Cards**: Every card possesses a **Top Face** and a **Bottom Face** with distinct actions (Damage, Block, Heal, Card Draw, Energy Gain, Repositioning).
- **Tactical Preparation Phase**: Spend energy each turn to **Flip** cards or **Rearrange** card order to program powerful elemental chain reactions before ending your turn.
- **Automated Interleaved Autoplay**: Once you click *Done Preparing*, your hand resolves sequentially from left to right, interleaving 1-to-1 with locked enemy intents.
- **10 Unique Elemental Traits & Reactions**: Experiment with dynamic card interactions like melting Ice into Water, igniting Vines into Fire, fanning flames with Air, or chaining Free Action Electricity.
- **Tournament Dungeon Runs**: Battle through multi-stage gauntlets featuring persistent Evergreen growth and Fire incineration mechanics across stages.
- **Card Pack Store & Deck Builder**: Earn gold, open 5-card Booster Packs, trade single cards, inspect full card rules, and manage saved 15-card custom decks.
- **Persistent Career Statistics**: Session progress, owned collection, active decks, and tournament win/loss statistics automatically persist to `save_data.json`.

---

## 🎮 Gameplay Mechanics

### 1. Preparation Phase (Energy Management)
- You start each turn with **3 Energy** and a hand of drawn cards (up to a 10-card hand limit).
- **Flip Card (1 Energy)**: Rotates a card in hand to reveal its alternate face. *(Air cards cost 0 Energy to flip; Ice cards have a locked face that cannot flip unless melted).*
- **Move Left / Right (1 Energy)**: Swaps card positions in hand. *(Air and Ice cards cost 0 Energy to rearrange).*

### 2. Autoplay Turn Resolution
- When you click **Done Preparing**, your hand executes left-to-right:
  - **Player Cards** resolve their active top faces, dealing damage, shielding hero HP, drawing cards, or shifting enemy positions.
  - **Enemy Actions** interleave 1-to-1 between your card plays in locked turn order.
  - **Slain Enemies** (`0 HP`) are immediately removed from combat and combat slots.

---

## 🔥 Elemental Synergies & Reactions

| Element | Icon | Passive Trait & Reaction Mechanic |
| :--- | :---: | :--- |
| **Fire** | 🔥 | Ignites **Vine** into Fire (resets growth), melts **Ice** into Water, heats **Metal** (+3 Power), and empowers trailing Fire cards (+1 Power). Evaporates pure Water cards. |
| **Ice** | ❄️ | **Locked Face**: Cannot flip unless melted into Water by Fire. **Slides effortlessly** (Costs 0 Energy to move). |
| **Water** | 💧 | **Defers Bottom Face**: Triggers secondary bottom face to water neighboring **Vine** cards (+2 permanent growth). |
| **Vine** | 🌿 | **Evergreen Growth**: Gains +2 permanent stat growth every time played. Retains growth across tournament stages! Scorched by Fire. |
| **Air** | 💨 | **Wind Flow**: Costs **0 Energy to flip and move**. Immune to Fire spread. Fans Fire (+2 Power boost to trailing Fire card). |
| **Electricity** | ⚡ | **Free Action**: Resolves immediately without consuming an interleaved enemy turn slot! Conducts through **Metal** (+5 Power). |
| **Stone** | 🪨 | **Heavy Weight**: Provides massive base damage/block stats, but triggers 2 immediate enemy turn actions. |
| **Swarm** | 🐝 | **Hive Mind**: Scales bonus damage/block dynamically based on contiguous Swarm group size in hand. |
| **Echo** | 🔊 | **Resonance**: Replays the previous card's top face at 50% power (rounded up). |
| **Metal** | 🛡️ | **Conductive Alloy**: Gains +3 Power when heated by Fire, and +5 Power when conducted by Electricity. |

---

## 🏆 Tournament Dungeons & Modes

Challenge progressively harder dungeon tiers:
1. **Novice Training Grounds**: 2 Stages | Entry: 0g | Reward: 50g + 1 Booster Pack
2. **Flame Caverns**: 3 Stages | Entry: 50g | Reward: 150g + 2 Booster Packs
3. **Glacial Spire**: 3 Stages | Entry: 100g | Reward: 300g + 3 Booster Packs
4. **Tempest Peak**: 4 Stages | Entry: 200g | Reward: 600g + 4 Booster Packs
5. **Obsidian Catacombs**: 5 Stages | Entry: 400g | Reward: 1200g + 6 Booster Packs

### Persistent Tournament Features
- **Evergreen Growth**: Vine growth gained in combat persists across all stages of a tournament run.
- **Fire Incineration**: If a Water card is evaporated by Fire, it is incinerated into ash for the remainder of the dungeon run.
- **Persistent Combat Log**: Scroll back through action logs from all previous stages of your current tournament run.

---

## 🛠️ Installation & Running the Game

### Prerequisites
- Python 3.9+
- Pygame

### Running Locally
```bash
# Clone or navigate to project directory
cd FlipCardAutoplay

# Run main GUI application
python main_gui.py
```

---

## 📂 Project Structure

```text
FlipCardAutoplay/
├── main_gui.py       # Main Application Entry Point & Pygame Window Loop
├── engine.py         # Core Game Logic, State Machine & Turn Resolution
├── models.py         # Data Structures (Card, CardFace, Player, Enemy, Element)
├── templates.py      # Predefined Card Catalog & CardFactory
├── collection.py     # Deck Validation, Card Library & JSON Save/Load Logic
├── shop.py           # Booster Pack opening & Marketplace transactions
├── tournament.py     # Tournament Tiers & Persistent Run Tracking
├── test_meta.py      # Automated Unit Test Suite (17 Tests)
└── ui/
    ├── app.py        # Pygame Screen Router, Rendering & Input Handlers
    ├── card_widget.py# Interactive Card Widget Rendering & Animation
    └── theme.py      # Color Palettes & UI Design Tokens
```

---

## 🧪 Running Unit Tests

Run the comprehensive unit test suite covering element interactions, save persistence, and turn resolution:
```bash
python test_meta.py
```

---

## 📄 License
Distributed under the MIT License.
