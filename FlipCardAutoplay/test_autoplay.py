from models import Player, Enemy, Element
from engine import Game
from templates import CardFactory

def run_test():
    player = Player("Hero", 50, starting_energy=3)
    enemies = [
        Enemy("Goblin A", 15),
        Enemy("Goblin B", 10),
        Enemy("Hobgoblin", 25)
    ]
    
    deck = [
        CardFactory.create_card("strike", "defend", elements={Element.FIRE}),
        CardFactory.create_card("strike", "snipe", elements={Element.ICE}),
        CardFactory.create_card("defend", "sweep", elements={Element.VINE}),
        CardFactory.create_card("strike", "panic_defend", elements={Element.METAL}),
        CardFactory.create_card("defend", "strike", elements={Element.WATER}),
        CardFactory.create_card("sweep", "snipe")
    ]
    
    game = Game(player, enemies, deck)
    
    # Simulate a turn
    print("====================")
    print("      TURN 1        ")
    print("====================")

    print(f"Deck: {[(c.top.name, c.bottom.name, [e.name for e in c.elements]) for c in game.draw_pile.cards]}")
    
    game.start_turn()
    print(f"Hand size: {len(game.hand.cards)}")
    for i, c in enumerate(game.hand.cards):
         elem_str = ", ".join(e.name for e in c.elements) if c.elements else "None"
         print(f"{i}: Top: {c.top.name} | Bottom: {c.bottom.name} | Elements: {elem_str}")

    top_card = game.draw_pile.peek_top_card()
    if top_card:
        print(f"Top card of draw pile: Top face={top_card.top.name}, Bottom face={top_card.bottom.name}")
    
    print("\nHand order before end of turn:")
    for i, c in enumerate(game.hand.cards):
         print(f"{i}: Top: {c.top.name} | Bottom: {c.bottom.name}")

    game.end_turn()

    print(f"\nStatus post Turn 1 => Destroyed Pile: {len(game.destroyed_pile.cards)}, Discard Pile: {len(game.discard_pile.cards)}")

    print("\n====================")
    print("      TURN 2        ")
    print("====================")
    
    print(f"Hand: {len(game.hand.cards)}, Discard: {len(game.discard_pile.cards)}, Draw Pile: {len(game.draw_pile.cards)}, Destroyed: {len(game.destroyed_pile.cards)}")
    
    game.start_turn()
    
    print("\nHand order after drawing:")
    for i, c in enumerate(game.hand.cards):
         elem_str = ", ".join(e.name for e in c.elements) if c.elements else "None"
         print(f"{i}: Top: {c.top.name} | Bottom: {c.bottom.name} | Elements: {elem_str}")
         
    game.end_turn()

if __name__ == "__main__":
    run_test()
