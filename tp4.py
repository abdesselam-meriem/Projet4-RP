import pygame
import sys
import copy
import time
import math

# Initialize Pygame
pygame.init()

# Colors
BACKGROUND = (40, 44, 52)
BOARD_COLOR = (101, 67, 33)
PIT_COLOR = (139, 90, 43)
HIGHLIGHT_COLOR = (255, 215, 0)
TEXT_COLOR = (255, 255, 255)
PLAYER1_COLOR = (52, 152, 219)    # Blue
PLAYER2_COLOR = (231, 76, 60)     # Red
SEED_COLOR = (241, 196, 15)       # Yellow
SEED_SHADOW = (189, 153, 11)      # Darker yellow

# Screen dimensions
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
BOARD_WIDTH = 800
BOARD_HEIGHT = 500

# Pit dimensions
PIT_RADIUS = 40
STORE_WIDTH = 80
STORE_HEIGHT = 300
PIT_SPACING = 100

class MancalaBoard:
    def __init__(self):
        self.board = {
            'A': 4, 'B': 4, 'C': 4, 'D': 4, 'E': 4, 'F': 4,
            'G': 4, 'H': 4, 'I': 4, 'J': 4, 'K': 4, 'L': 4,
            'store1': 0, 'store2': 0
        }
        self.player1_pits = ('A', 'B', 'C', 'D', 'E', 'F')
        self.player2_pits = ('G', 'H', 'I', 'J', 'K', 'L')
        self.opposite = {
            'A': 'L', 'B': 'K', 'C': 'J', 'D': 'I', 'E': 'H', 'F': 'G',
            'G': 'F', 'H': 'E', 'I': 'D', 'J': 'C', 'K': 'B', 'L': 'A'
        }
        self.next_pit = {
            'A': 'B', 'B': 'C', 'C': 'D', 'D': 'E', 'E': 'F', 'F': 'store1',
            'store1': 'L', 'L': 'K', 'K': 'J', 'J': 'I', 'I': 'H', 'H': 'G',
            'G': 'store2', 'store2': 'A'
        }

    def possibleMoves(self, player):
        """Return list of possible moves for player"""
        if player == 'player1':
            return [p for p in self.player1_pits if self.board[p] > 0]
        else:  # player2
            return [p for p in self.player2_pits if self.board[p] > 0]

    def doMove(self, player, pit):
        """
        Execute a move for the given player from the given pit.
        Returns True if player gets another turn, False otherwise.
        """
        seeds = self.board[pit]
        self.board[pit] = 0
        current = pit
        
        extra_turn = False
        
        # Distribute seeds
        while seeds > 0:
            current = self.next_pit[current]
            
            # Skip opponent's store
            if player == 'player1' and current == 'store2':
                continue
            if player == 'player2' and current == 'store1':
                continue
            
            self.board[current] += 1
            seeds -= 1
        
        # Check for capture
        if player == 'player1' and current in self.player1_pits and self.board[current] == 1:
            opp = self.opposite[current]
            if self.board[opp] > 0:
                # Capture opposite seeds + the last seed
                captured = self.board[opp] + 1
                self.board['store1'] += captured
                self.board[current] = 0
                self.board[opp] = 0
                
        elif player == 'player2' and current in self.player2_pits and self.board[current] == 1:
            opp = self.opposite[current]
            if self.board[opp] > 0:
                # Capture opposite seeds + the last seed
                captured = self.board[opp] + 1
                self.board['store2'] += captured
                self.board[current] = 0
                self.board[opp] = 0
        
        # Check for extra turn
        if (player == 'player1' and current == 'store1') or \
           (player == 'player2' and current == 'store2'):
            extra_turn = True
        
        # Check if game should end
        player1_empty = all(self.board[p] == 0 for p in self.player1_pits)
        player2_empty = all(self.board[p] == 0 for p in self.player2_pits)
        
        if player1_empty or player2_empty:
            # Collect remaining seeds
            if player1_empty:
                remaining = sum(self.board[p] for p in self.player2_pits)
                self.board['store2'] += remaining
                for p in self.player2_pits:
                    self.board[p] = 0
            else:
                remaining = sum(self.board[p] for p in self.player1_pits)
                self.board['store1'] += remaining
                for p in self.player1_pits:
                    self.board[p] = 0
        
        return extra_turn


class Game:
    """Represents a node in the search tree"""
    
    COMPUTER = 1      # MAX player
    HUMAN = -1        # MIN player
    
    def __init__(self, state, computer_is_player1=True):
        self.state = state
        
        if computer_is_player1:
            self.playerSide = {
                self.COMPUTER: 'player1',
                self.HUMAN: 'player2'
            }
        else:
            self.playerSide = {
                self.COMPUTER: 'player2',
                self.HUMAN: 'player1'
            }
    
    def gameOver(self):
        """Check if game is over"""
        player1_empty = all(self.state.board[p] == 0 for p in self.state.player1_pits)
        player2_empty = all(self.state.board[p] == 0 for p in self.state.player2_pits)
        
        if player1_empty or player2_empty:
            # Collect remaining seeds
            if player1_empty:
                remaining = sum(self.state.board[p] for p in self.state.player2_pits)
                self.state.board['store2'] += remaining
                for p in self.state.player2_pits:
                    self.state.board[p] = 0
            else:
                remaining = sum(self.state.board[p] for p in self.state.player1_pits)
                self.state.board['store1'] += remaining
                for p in self.state.player1_pits:
                    self.state.board[p] = 0
            return True
        return False
    
    def findWinner(self):
        """Find the winner"""
        if not self.gameOver():
            # Force collection of remaining seeds
            player1_empty = all(self.state.board[p] == 0 for p in self.state.player1_pits)
            player2_empty = all(self.state.board[p] == 0 for p in self.state.player2_pits)
            
            if player1_empty or player2_empty:
                self.gameOver()
        
        store1 = self.state.board['store1']
        store2 = self.state.board['store2']
        
        if store1 > store2:
            return 'player1', store1, store2
        elif store2 > store1:
            return 'player2', store2, store1
        else:
            return 'draw', store1, store2
    
    def evaluate(self):
        """Evaluation function for Minimax"""
        computer_side = self.playerSide[self.COMPUTER]
        
        if computer_side == 'player1':
            computer_store = self.state.board['store1']
            human_store = self.state.board['store2']
        else:
            computer_store = self.state.board['store2']
            human_store = self.state.board['store1']
        
        return computer_store - human_store


class MancalaGUI:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Mancala Game - Adversarial Search Project")
        
        # Fonts
        self.title_font = pygame.font.Font(None, 48)
        self.normal_font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 28)
        
        # Game state
        self.board = MancalaBoard()
        self.difficulty = None
        self.max_depth = 3
        self.computer_is_player1 = False
        self.game = Game(self.board, self.computer_is_player1)
        self.current_player = 'player1'
        self.selected_pit = None
        self.message = ""
        self.message_timer = 0
        self.thinking = False
        self.game_over = False
        
        # Pit positions
        self.pit_positions = {}
        self.setup_pit_positions()
        
        # Animation
        self.animating = False
        self.animation_seeds = []
        self.animation_frame = 0
        
        # Difficulty buttons
        self.difficulty_buttons = {
            "easy": pygame.Rect(300, 350, 120, 50),
            "medium": pygame.Rect(440, 350, 120, 50),
            "hard": pygame.Rect(580, 350, 120, 50)
        }
        
        # Play again button
        self.play_again_button = pygame.Rect(400, 550, 200, 50)
    
    def setup_pit_positions(self):
        """Setup screen positions for all pits"""
        board_center_x = SCREEN_WIDTH // 2
        board_center_y = SCREEN_HEIGHT // 2
        
        # Player 2 pits (top row - G to L, displayed right to left)
        for i, pit in enumerate(['L', 'K', 'J', 'I', 'H', 'G']):
            x = board_center_x + (2.5 - i) * PIT_SPACING
            y = board_center_y - 150
            self.pit_positions[pit] = (x, y)
        
        # Player 1 pits (bottom row - A to F)
        for i, pit in enumerate(['A', 'B', 'C', 'D', 'E', 'F']):
            x = board_center_x + (i - 2.5) * PIT_SPACING
            y = board_center_y + 150
            self.pit_positions[pit] = (x, y)
        
        # Stores
        self.pit_positions['store2'] = (board_center_x - 350, board_center_y)  # Left store (Player 2)
        self.pit_positions['store1'] = (board_center_x + 350, board_center_y)  # Right store (Player 1)
    
    def draw_rounded_rect(self, surface, rect, color, radius=10):
        """Draw a rectangle with rounded corners"""
        pygame.draw.rect(surface, color, rect, border_radius=radius)
    
    def draw_pit(self, x, y, count, label, is_store=False, is_highlighted=False):
        """Draw a pit or store"""
        color = HIGHLIGHT_COLOR if is_highlighted else PIT_COLOR
        
        if is_store:
            # Draw store
            store_rect = pygame.Rect(x - STORE_WIDTH//2, y - STORE_HEIGHT//2, STORE_WIDTH, STORE_HEIGHT)
            self.draw_rounded_rect(self.screen, store_rect, color)
            
            # Draw seeds in store
            if count > 0:
                self.draw_seeds_in_store(x, y, count)
            
            # Draw store label
            store_label = "YOU" if label == 'store1' else "COMP"
            label_text = self.small_font.render(f"{store_label}: {count}", True, TEXT_COLOR)
            self.screen.blit(label_text, (x - label_text.get_width()//2, y + STORE_HEIGHT//2 + 10))
        else:
            # Draw regular pit
            pygame.draw.circle(self.screen, color, (x, y), PIT_RADIUS)
            pygame.draw.circle(self.screen, (0, 0, 0), (x, y), PIT_RADIUS, 2)  # Border
            
            # Draw seeds in pit
            if count > 0:
                self.draw_seeds_in_pit(x, y, count)
            
            # Draw pit label
            label_text = self.small_font.render(f"{label} ({count})", True, TEXT_COLOR)
            self.screen.blit(label_text, (x - label_text.get_width()//2, y + PIT_RADIUS + 10))
    
    def draw_seeds_in_pit(self, x, y, count):
        """Draw seeds in a circular pit"""
        if count <= 12:
            # Draw individual seeds
            for i in range(count):
                angle = 2 * math.pi * i / count
                seed_x = x + int(PIT_RADIUS * 0.6 * math.cos(angle))
                seed_y = y + int(PIT_RADIUS * 0.6 * math.sin(angle))
                
                # Seed shadow
                pygame.draw.circle(self.screen, SEED_SHADOW, (seed_x + 2, seed_y + 2), 6)
                # Seed
                pygame.draw.circle(self.screen, SEED_COLOR, (seed_x, seed_y), 6)
                pygame.draw.circle(self.screen, (0, 0, 0), (seed_x, seed_y), 6, 1)  # Border
        else:
            # Just show number for many seeds
            seed_text = self.small_font.render(str(count), True, SEED_COLOR)
            self.screen.blit(seed_text, (x - seed_text.get_width()//2, y - seed_text.get_height()//2))
    
    def draw_seeds_in_store(self, x, y, count):
        """Draw seeds in a store"""
        # Draw seeds in a vertical arrangement
        if count <= 24:
            # Draw individual seeds
            cols = 3
            rows = (count + cols - 1) // cols
            
            for i in range(count):
                col = i % cols
                row = i // cols
                
                seed_x = x - STORE_WIDTH//3 + col * (STORE_WIDTH//3)
                seed_y = y - STORE_HEIGHT//3 + row * 15
                
                # Seed shadow
                pygame.draw.circle(self.screen, SEED_SHADOW, (seed_x + 2, seed_y + 2), 5)
                # Seed
                pygame.draw.circle(self.screen, SEED_COLOR, (seed_x, seed_y), 5)
                pygame.draw.circle(self.screen, (0, 0, 0), (seed_x, seed_y), 5, 1)  # Border
        else:
            # Just show number for many seeds
            seed_text = self.small_font.render(str(count), True, SEED_COLOR)
            self.screen.blit(seed_text, (x - seed_text.get_width()//2, y - seed_text.get_height()//2))
    
    def draw_board(self):
        """Draw the entire game board"""
        # Draw background
        self.screen.fill(BACKGROUND)
        
        # Draw title
        title_text = self.title_font.render("MANCALA GAME", True, TEXT_COLOR)
        self.screen.blit(title_text, (SCREEN_WIDTH//2 - title_text.get_width()//2, 20))
        
        # Draw current player
        player_text = f"Current Turn: {'YOU' if self.current_player == 'player1' else 'COMPUTER'}"
        turn_text = self.normal_font.render(player_text, True, 
                                           PLAYER1_COLOR if self.current_player == 'player1' else PLAYER2_COLOR)
        self.screen.blit(turn_text, (SCREEN_WIDTH//2 - turn_text.get_width()//2, 80))
        
        # Draw scores
        score_text = f"Score - YOU: {self.board.board['store1']}  |  COMPUTER: {self.board.board['store2']}"
        score_surface = self.normal_font.render(score_text, True, TEXT_COLOR)
        self.screen.blit(score_surface, (SCREEN_WIDTH//2 - score_surface.get_width()//2, 120))
        
        # Draw board background
        board_rect = pygame.Rect(
            SCREEN_WIDTH//2 - BOARD_WIDTH//2,
            SCREEN_HEIGHT//2 - BOARD_HEIGHT//2,
            BOARD_WIDTH,
            BOARD_HEIGHT
        )
        self.draw_rounded_rect(self.screen, board_rect, BOARD_COLOR, 20)
        
        # Draw all pits
        for pit, (x, y) in self.pit_positions.items():
            is_store = pit in ['store1', 'store2']
            is_highlighted = (pit == self.selected_pit) or \
                            (not self.thinking and 
                             not self.game_over and 
                             self.current_player == 'player1' and 
                             pit in self.board.possibleMoves('player1'))
            
            self.draw_pit(x, y, self.board.board[pit], pit, is_store, is_highlighted)
        
        # Draw player labels
        player1_label = self.normal_font.render("YOUR PITS (A-F)", True, PLAYER1_COLOR)
        player2_label = self.normal_font.render("COMPUTER PITS (G-L)", True, PLAYER2_COLOR)
        
        self.screen.blit(player1_label, (SCREEN_WIDTH//2 - player1_label.get_width()//2, SCREEN_HEIGHT//2 + 220))
        self.screen.blit(player2_label, (SCREEN_WIDTH//2 - player2_label.get_width()//2, SCREEN_HEIGHT//2 - 240))
        
        # Draw message
        if self.message and self.message_timer > 0:
            message_color = PLAYER1_COLOR if "You" in self.message else PLAYER2_COLOR
            if "extra turn" in self.message.lower():
                message_color = HIGHLIGHT_COLOR
            
            message_surface = self.normal_font.render(self.message, True, message_color)
            self.screen.blit(message_surface, 
                           (SCREEN_WIDTH//2 - message_surface.get_width()//2, 
                            SCREEN_HEIGHT - 100))
        
        # Draw thinking indicator
        if self.thinking:
            thinking_text = self.normal_font.render("Computer is thinking...", True, PLAYER2_COLOR)
            self.screen.blit(thinking_text, (SCREEN_WIDTH//2 - thinking_text.get_width()//2, SCREEN_HEIGHT - 150))
        
        # Draw difficulty info
        if self.difficulty:
            diff_text = f"Difficulty: {self.difficulty.upper()}"
            diff_surface = self.small_font.render(diff_text, True, TEXT_COLOR)
            self.screen.blit(diff_surface, (20, 20))
    
    def draw_difficulty_screen(self):
        """Draw the difficulty selection screen"""
        self.screen.fill(BACKGROUND)
        
        # Draw title
        title_text = self.title_font.render("MANCALA GAME", True, TEXT_COLOR)
        self.screen.blit(title_text, (SCREEN_WIDTH//2 - title_text.get_width()//2, 100))
        
        subtitle_text = self.normal_font.render("Adversarial Search Project", True, TEXT_COLOR)
        self.screen.blit(subtitle_text, (SCREEN_WIDTH//2 - subtitle_text.get_width()//2, 160))
        
        # Draw instructions
        choose_text = self.normal_font.render("Choose Difficulty Level:", True, TEXT_COLOR)
        self.screen.blit(choose_text, (SCREEN_WIDTH//2 - choose_text.get_width()//2, 250))
        
        # Draw difficulty buttons
        for diff, rect in self.difficulty_buttons.items():
            color = PLAYER1_COLOR if diff == "medium" else (100, 100, 100)
            self.draw_rounded_rect(self.screen, rect, color)
            
            diff_text = self.normal_font.render(diff.upper(), True, TEXT_COLOR)
            self.screen.blit(diff_text, 
                           (rect.centerx - diff_text.get_width()//2,
                            rect.centery - diff_text.get_height()//2))
            
            # Draw description
            desc_y = rect.bottom + 10
            if diff == "easy":
                desc = "You start, simple AI"
            elif diff == "medium":
                desc = "You start, smarter AI"
            else:
                desc = "AI starts, very smart"
            
            desc_text = self.small_font.render(desc, True, TEXT_COLOR)
            self.screen.blit(desc_text, 
                           (rect.centerx - desc_text.get_width()//2, desc_y))
        
        # Draw rules
        rules = [
            "Rules:",
            "• Click your pits (A-F) to move seeds",
            "• Seeds move counterclockwise",
            "• Last seed in empty pit captures opposite seeds",
            "• Last seed in your store gives extra turn",
            "• Most seeds in store wins!"
        ]
        
        for i, rule in enumerate(rules):
            rule_text = self.small_font.render(rule, True, TEXT_COLOR)
            self.screen.blit(rule_text, (SCREEN_WIDTH//2 - 250, 450 + i * 30))
    
    def draw_game_over_screen(self):
        """Draw the game over screen"""
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))  # Black with transparency
        self.screen.blit(overlay, (0, 0))
        
        # Game over text
        game_over_text = self.title_font.render("GAME OVER", True, HIGHLIGHT_COLOR)
        self.screen.blit(game_over_text, (SCREEN_WIDTH//2 - game_over_text.get_width()//2, 200))
        
        # Winner text
        winner, player1_score, player2_score = self.game.findWinner()
        
        if winner == 'draw':
            result_text = "IT'S A DRAW!"
            color = TEXT_COLOR
        elif winner == 'player1':
            result_text = "YOU WIN! 🎉"
            color = PLAYER1_COLOR
        else:
            result_text = "COMPUTER WINS!"
            color = PLAYER2_COLOR
        
        result_surface = self.title_font.render(result_text, True, color)
        self.screen.blit(result_surface, (SCREEN_WIDTH//2 - result_surface.get_width()//2, 280))
        
        # Scores
        scores_text = f"Final Score - YOU: {player1_score}  |  COMPUTER: {player2_score}"
        scores_surface = self.normal_font.render(scores_text, True, TEXT_COLOR)
        self.screen.blit(scores_surface, (SCREEN_WIDTH//2 - scores_surface.get_width()//2, 350))
        
        # Play again button
        self.draw_rounded_rect(self.screen, self.play_again_button, PLAYER1_COLOR)
        play_again_text = self.normal_font.render("PLAY AGAIN", True, TEXT_COLOR)
        self.screen.blit(play_again_text, 
                       (self.play_again_button.centerx - play_again_text.get_width()//2,
                        self.play_again_button.centery - play_again_text.get_height()//2))
    
    def get_pit_at_pos(self, pos):
        """Get which pit was clicked"""
        for pit, (x, y) in self.pit_positions.items():
            if pit in ['store1', 'store2']:
                # Store is rectangular
                store_rect = pygame.Rect(x - STORE_WIDTH//2, y - STORE_HEIGHT//2, STORE_WIDTH, STORE_HEIGHT)
                if store_rect.collidepoint(pos):
                    return pit
            else:
                # Pit is circular
                distance = math.sqrt((pos[0] - x)**2 + (pos[1] - y)**2)
                if distance <= PIT_RADIUS:
                    return pit
        return None
    
    def set_message(self, message, duration=2000):
        """Set a temporary message"""
        self.message = message
        self.message_timer = duration
    
    def handle_click(self, pos):
        """Handle mouse click"""
        if not self.difficulty:
            # Difficulty selection screen
            for diff, rect in self.difficulty_buttons.items():
                if rect.collidepoint(pos):
                    self.difficulty = diff
                    
                    # Set game parameters based on difficulty
                    if diff == "easy":
                        self.max_depth = 2
                        self.computer_is_player1 = False
                    elif diff == "medium":
                        self.max_depth = 3
                        self.computer_is_player1 = False
                    else:  # hard
                        self.max_depth = 4
                        self.computer_is_player1 = True
                        self.current_player = 'player1' if not self.computer_is_player1 else 'player2'
                    
                    self.game = Game(self.board, self.computer_is_player1)
                    return
        elif self.game_over:
            # Game over screen
            if self.play_again_button.collidepoint(pos):
                self.reset_game()
            return
        elif not self.thinking and self.current_player == 'player1' and not self.game_over:
            # Player's turn
            pit = self.get_pit_at_pos(pos)
            
            if pit and pit in self.board.possibleMoves('player1'):
                self.selected_pit = pit
                
                # Do the move
                extra_turn = self.board.doMove('player1', pit)
                
                if extra_turn:
                    self.set_message("Extra turn! You get to go again!", 1500)
                    # Player gets another turn, so current_player stays 'player1'
                else:
                    self.current_player = 'player2'
                    self.set_message(f"You moved from {pit}. Computer's turn...", 1500)
                
                # Check if game is over
                if self.game.gameOver():
                    self.game_over = True
                
                self.selected_pit = None
    
    def computer_move(self):
        """Make computer move using Minimax"""
        if self.thinking or self.current_player != 'player2' or self.game_over:
            return
        
        self.thinking = True
        self.set_message("Computer is thinking...", 0)
        
        # Small delay to show thinking
        pygame.time.delay(500)
        
        # Get computer's move
        best_value, best_pit = self.minimax_alphabeta(
            self.game, 
            1,  # COMPUTER
            self.max_depth, 
            -float('inf'), 
            float('inf')
        )
        
        if best_pit:
            self.selected_pit = best_pit
            
            # Do the move
            extra_turn = self.board.doMove('player2', best_pit)
            
            if extra_turn:
                self.set_message("Computer gets an extra turn!", 1500)
                # Computer gets another turn, so current_player stays 'player2'
            else:
                self.current_player = 'player1'
                self.set_message(f"Computer moved from {best_pit}. Your turn!", 1500)
            
            # Check if game is over
            if self.game.gameOver():
                self.game_over = True
        
        self.selected_pit = None
        self.thinking = False
    
    def minimax_alphabeta(self, game, player, depth, alpha, beta):
        """
        Minimax algorithm with Alpha-Beta pruning.
        Returns: (best_value, best_pit)
        """
        # Terminal condition
        if game.gameOver() or depth == 0:
            bestValue = game.evaluate()
            return bestValue, None
        
        # MAX player (COMPUTER)
        if player == 1:
            bestValue = -float('inf')
            bestPit = None
            
            possible_moves = game.state.possibleMoves(game.playerSide[player])
            
            for pit in possible_moves:
                # Create a deep copy of the game state
                child_game = copy.deepcopy(game)
                
                # Execute the move
                extra_turn = child_game.state.doMove(game.playerSide[player], pit)
                
                # If extra turn, same player moves again
                if extra_turn:
                    value, _ = self.minimax_alphabeta(child_game, player, depth-1, alpha, beta)
                else:
                    value, _ = self.minimax_alphabeta(child_game, -player, depth-1, alpha, beta)
                
                if value > bestValue:
                    bestValue = value
                    bestPit = pit
                
                # Alpha-Beta pruning
                if bestValue >= beta:
                    break
                
                if bestValue > alpha:
                    alpha = bestValue
            
            return bestValue, bestPit
        
        # MIN player (HUMAN)
        else:
            bestValue = float('inf')
            bestPit = None
            
            possible_moves = game.state.possibleMoves(game.playerSide[player])
            
            for pit in possible_moves:
                # Create a deep copy of the game state
                child_game = copy.deepcopy(game)
                
                # Execute the move
                extra_turn = child_game.state.doMove(game.playerSide[player], pit)
                
                # If extra turn, same player moves again
                if extra_turn:
                    value, _ = self.minimax_alphabeta(child_game, player, depth-1, alpha, beta)
                else:
                    value, _ = self.minimax_alphabeta(child_game, -player, depth-1, alpha, beta)
                
                if value < bestValue:
                    bestValue = value
                    bestPit = pit
                
                # Alpha-Beta pruning
                if bestValue <= alpha:
                    break
                
                if bestValue < beta:
                    beta = bestValue
            
            return bestValue, bestPit
    
    def reset_game(self):
        """Reset the game to initial state"""
        self.board = MancalaBoard()
        self.difficulty = None
        self.current_player = 'player1'
        self.selected_pit = None
        self.message = ""
        self.message_timer = 0
        self.thinking = False
        self.game_over = False
        self.game = Game(self.board, self.computer_is_player1)
    
    def update(self):
        """Update game state"""
        # Update message timer
        if self.message_timer > 0:
            self.message_timer -= 1
        
        # Handle computer move
        if not self.thinking and self.current_player == 'player2' and not self.game_over and self.difficulty:
            pygame.time.delay(1000)  # Brief pause before computer moves
            self.computer_move()
    
    def run(self):
        """Main game loop"""
        clock = pygame.time.Clock()
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        self.handle_click(event.pos)
            
            # Update game state
            self.update()
            
            # Draw everything
            if not self.difficulty:
                self.draw_difficulty_screen()
            elif self.game_over:
                self.draw_board()
                self.draw_game_over_screen()
            else:
                self.draw_board()
            
            pygame.display.flip()
            clock.tick(60)
        
        pygame.quit()
        sys.exit()


def main():
    """Main function"""
    print("Starting Mancala with PyGame GUI...")
    game = MancalaGUI()
    game.run()


if __name__ == "__main__":
    main()