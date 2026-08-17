# FlipCard Autoplay: Elemental Dungeon Crawler

**FlipCard Autoplay** is a strategic deckbuilding auto-battler built with Python and Pygame. Players craft 15-card decks of dual-faced elemental cards, manipulate their hand during a tactical preparation phase, and trigger automated turn resolutions against lethal dungeon encounters.

Eventually I would like for each tournament to play more like a roguelike, allowing the player to unlock modifications to their starting deck. My hope is that the initial deckbuilding grants players more deck identity and pre-game strategizing while making adjustments throughout tournament play that can unlock broken combos and unforeseen interactions to add replayability, combining benefits of traditional TCGs with more modern roguelike deckbuilders.

The intent is that unlocking the cards is a relatively short tutorial period, and players would pretty quickly be able to build whatever deck they want. They would then experiment with different starting setups and progress through the tournaments, earning money that could later be used on bigger tournaments, players classes, gameplay modifiers, and cosmetic unlocks.

---

## 🌟 Key Features

- **Dual-Faced Flip Cards**: Every card possesses a **Top Face** and a **Bottom Face** with distinct actions (Damage, Block, Heal, Card Draw, Energy Gain, Repositioning).
- **Tactical Preparation Phase**: Spend energy each turn to **Flip** cards or **Rearrange** card order to program powerful elemental chain reactions before ending your turn.
- **Automated Interleaved Autoplay**: Once you click *Done Preparing*, your hand resolves sequentially from left to right, interleaving 1-to-1 with locked enemy intents.
- **10 Unique Elemental Traits & Reactions**: Experiment with dynamic card interactions like melting Ice into Water, igniting Vines into Fire, fanning flames with Air, or chaining Free Action Electricity.
- **Tournament Dungeon Runs**: Battle through multi-stage gauntlets. Some cards can have effects that persist between rounds.
- **Card Pack Store & Deck Builder**: Earn gold, open 5-card Booster Packs, trade single cards, inspect full card rules, and manage saved 15-card custom decks.
- **Persistent Career Statistics**: Session progress, owned collection, active decks, and tournament win/loss statistics automatically persist to `save_data.json`.

---

## 🎮 Gameplay Mechanics

### 1. Preparation Phase (Energy Management)
- You start each turn with **3 Energy** and 5 cards.
- **Flip Card (1 Energy)**: Rotates a card in hand to reveal its alternate face. *(Air cards cost 0 Energy to flip; Ice cards have a locked face that cannot flip unless melted).*
- **Move Left / Right (1 Energy)**: Swaps card positions in hand. *(Air and Ice cards cost 0 Energy to rearrange).*

### 2. Autoplay Turn Resolution
- When you click **Done Preparing**, your hand executes left-to-right:
  - **Player Cards** resolve their active top faces, dealing damage, shielding hero HP, drawing cards, or shifting enemy positions.
  - **Enemy Actions** interleave 1-to-1 between your card plays in locked turn order.
  - **Slain Enemies** (`0 HP`) are immediately removed from combat and lose their turn.

---

## 🔥 Elemental Synergies & Reactions

| Element | Icon | Passive Trait & Reaction Mechanic |
| :--- | :---: | :--- |
| **Water** | 💧 | **Makes Waves**: Top face plays now, bottom face plays alongside next card. Waters neighboring **Vine** cards (+2 growth). |
| **Vine** | 🌿 | **Growth**: Gains +2 stat growth every time played. Scorched by **Fire**, resetting growth or converting to **Fire** if no growth. |
| **Air** | 💨 | **Wind Flow**: Costs **0 Energy to flip and move**. Immune to **Fire** spread. Fans **Fire** (+2 Power boost to trailing Fire card). |
| **Electricity** | ⚡ | **Free Action**: Resolves immediately without consuming an interleaved enemy turn slot! Conducts through **Metal** (+5 Power to consecutive cards). |
| **Stone** | 🪨 | **Heavy Weight**: Provides massive base stats, but triggers 2 immediate enemy turn actions. |
| **Swarm** | 🐝 | **Hive Mind**: Scales bonus damage/block dynamically based on contiguous **Swarm** group size in hand (+2*(N-1)). |
| **Echo** | 🔊 | **Resonance**: Replays the previous card's top face at lower power. |
| **Fire** | 🔥 | Ignites **Vine** (resets growth, converts to **Fire** if no growth), melts **Ice** into **Water**, heats **Metal** (+3 Power), and empowers trailing **Fire** cards (+1 Power). Evaporates **Water** cards into non-elemental cards. Destroys non-elemental cards. |
| **Ice** | ❄️ | **Slippery**: Cannot flip unless melted into **Water** by **Fire**. **Slides effortlessly** (Costs 0 Energy to move). |
| **Metal** | 🛡️ | **Conductive Alloy**: Gains +3 Power when heated by **Fire**, and +5 Power when conducted by **Electricity**. |

---

## 🏆 Tournament Dungeons & Modes

Challenge progressively harder dungeon tiers:
1. **Bronze Amateur Cup**: 3 Stages | Entry: 0g | Reward: 150g + 1 Booster Pack
2. **Silver Dungeon Trial**: 3 Stages | Entry: 50g | Reward: 350g + 2 Booster Packs
3. **Gold Master Championship**: 3 Stages | Entry: 100g | Reward: 1000g + 4 Booster Packs

All of these numbers need adjustments, as do prices in the shop.

---

## Future Intentions

Add more cards: many more interesting abilities to be experimented with:
- Something like power cards that have persistent effects between turns
- Healing
- Impact enemies in some way other than damage & block (like weak, vulnerable, etc.)
- Flip other cards
- Amplify the effects of certain elements

Balance cards:
- Most cards have been auto-generated without testing or regard for balance
- Some attempt in sim_balance.py and auto_balance.py to automatically tune cards, but these need a ton of work
- Will likely do a first pass of playing through with some standard deck setups to see if any cards/combos are obviously busted or super weak 
  
Add classes: 
- Can empower certain strategies/elements
- More versatile effects like additional energy or a free card flip/move every turn

Add card adjustments during tournaments:
- Make the tournaments more like a modern roguelike deckbuilder, allowing the player to modify their deck by adding elements, buffing cards, removing cards, etc.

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

## Disclaimer
All code & most of this README written by Gemini 3.6 Flash
