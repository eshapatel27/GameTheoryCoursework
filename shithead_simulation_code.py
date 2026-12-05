import random
random.seed(123) # for reproducibility
special_cards = {7, 8, 2, 10, 15}
wild_cards = {2, 10, 15}

class Shithead:
    def  __init__(self, p1_strategy, p2_strategy, starting_player):
        self.deck = self.create_deck()
        random.shuffle(self.deck)

        self.p1 = Player("Player 1", p1_strategy)
        self.p2 = Player("Player 2", p2_strategy)

        self.deal_cards()

        self.discard_pile = []
        self.current_player = starting_player
        self.winner = None

    def create_deck(self):
        deck = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14] * 4 + [15] * 2
        return deck

    def deal_cards(self):
        self.p1.hand = self.deck[:3]
        self.p2.hand = self.deck[3:6]
        self.p1.face_up = self.deck[6:9]
        self.p2.face_up = self.deck[9:12]
        self.p1.face_down = self.deck[12:15]
        self.p2.face_down = self.deck[15:18]
        self.deck = self.deck[18:]

    @property
    def governing_card(self):
        for card in reversed(self.discard_pile):
            if card != 15:
                return card
        return None

    def legal_play(self, card):
        wild_cards = {2, 10, 15}

        if card in wild_cards:
            return True

        if self.governing_card is None or self.governing_card == 2:
            return True

        if self.governing_card == 7:
            return card <= 7

        return card >= self.governing_card

    def get_legal_cards(self, player):
        if player.hand:
            return [card for card in player.hand if self.legal_play(card)]
        elif player.face_up:
            return [card for card in player.face_up if self.legal_play(card)]
        else:
            return []

    def turn(self):
        if self.winner is not None:
            return

        player = self.p1 if self.current_player == 0 else self.p2

        if not player.hand and not player.face_up and player.face_down:
            random_index = random.randint(0, len(player.face_down) - 1)
            revealed = player.face_down[random_index]
            if self.legal_play(revealed):
                self.play_card(revealed, player)
                if self.winner is not None:
                    return 
                if revealed != 8 and revealed != 10:
                    self.current_player = 1 - self.current_player
                return
            else:
                player.face_down.remove(revealed)
                player.hand.append(revealed)
                player.hand.extend(self.discard_pile)
                self.discard_pile.clear()
                self.current_player = 1 - self.current_player
                return 
        else:
            legal_cards = self.get_legal_cards(player)
            chosen = player.choose_card(legal_cards)

        if chosen is None:
            player.hand.extend(self.discard_pile)
            self.discard_pile.clear()
            self.current_player = 1 - self.current_player
            return 

        self.play_card(chosen, player)

        if self.winner is not None:
            return

        if chosen!=8 and chosen!=10:
            self.current_player = 1 - self.current_player


    def play_card(self, card, player):
        if not self.legal_play(card):
            raise ValueError("Illegal card played")

        if player.hand:
            if card not in player.hand:
                raise ValueError("Card not in player's hand")
            player.hand.remove(card)
        elif player.face_up:
            if card not in player.face_up:
                raise ValueError("Card not in player's face-up cards")
            player.face_up.remove(card)
        else:
            if card not in player.face_down:
                raise ValueError("Card not in player's face-down cards")
            player.face_down.remove(card)

        if card == 10:
            self.discard_pile.clear()
        else:
            self.discard_pile.append(card)

        while len(player.hand) < 3 and self.deck:
            player.hand.append(self.deck.pop())

        if not player.hand and not player.face_up and not player.face_down:
            self.winner = player.name
            

class Player:
    def __init__(self, name, strategy):
        self.name = name
        self.strategy = strategy
        self.hand = []
        self.face_up = []
        self.face_down = []

    def choose_card(self, legal_cards):
        if not legal_cards:
            return None

        if self.strategy == "lowest":
            non_wilds = [c for c in legal_cards if c not in wild_cards]
            if non_wilds:
                return min(non_wilds)
            else:
                return min(legal_cards)

        if self.strategy == "highest":
            non_wilds = [c for c in legal_cards if c not in wild_cards]
            if non_wilds:
                return max(non_wilds)
            else:
                return min(legal_cards)

        if self.strategy == "preserve_special":
            non_special = [c for c in legal_cards if c not in special_cards]
            available_special_cards = [c for c in legal_cards if c in special_cards]
            if non_special:
                index = random.randint(0, len(non_special) - 1)
                return non_special[index]
            
            if 7 in available_special_cards:
                    return 7
            if 8 in available_special_cards:
                    return 8
            return min(available_special_cards)

        
def simulate_game(p1_strategy, p2_strategy, starting_player, max_turns=2000):
    game = Shithead(p1_strategy, p2_strategy, starting_player)
    turns = 0

    while game.winner is None and turns < max_turns:
        game.turn()
        turns += 1

    return game.winner, turns

strategies = ["lowest", "highest", "preserve_special"]
n_games = 5000

results = {(s1, s2): {"p1_wins": 0, "p2_wins": 0, "None": 0}
           for s1 in strategies for s2 in strategies}


current_starting_player = 0
for s1 in strategies:
    for s2 in strategies:
        for _ in range(n_games):
            winner, _ = simulate_game(s1, s2, current_starting_player)
            current_starting_player = 1 - current_starting_player
            if winner == "Player 1":
                results[(s1, s2)]["p1_wins"] += 1
            elif winner == "Player 2":
                results[(s1, s2)]["p2_wins"] += 1
            else:
                results[(s1, s2)]["None"] += 1
        
print(results)