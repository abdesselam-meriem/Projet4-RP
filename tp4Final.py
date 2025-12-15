import pygame
import sys
import copy
import math
import time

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
BUTTON_COLOR = (70, 130, 180)     # Steel Blue
BUTTON_HOVER = (100, 149, 237)    # Cornflower Blue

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

class Button:
    def __init__(self, x, y, width, height, text, font, color=BUTTON_COLOR, hover_color=BUTTON_HOVER):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.color = color
        self.hover_color = hover_color
        self.hover = False
        
    def draw(self, screen):
        color = self.hover_color if self.hover else self.color
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        pygame.draw.rect(screen, TEXT_COLOR, self.rect, 2, border_radius=8)
        
        text_surface = self.font.render(self.text, True, TEXT_COLOR)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hover = self.rect.collidepoint(pos)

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
        # Modified next_pit to NOT give extra turn when landing in store
        self.next_pit = {
            'A': 'B', 'B': 'C', 'C': 'D', 'D': 'E', 'E': 'F', 'F': 'store1',
            'store1': 'G', 'G': 'H', 'H': 'I', 'I': 'J', 'J': 'K', 'K': 'L',
            'L': 'store2', 'store2': 'A'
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
        Returns False (no extra turns since we removed that rule).
        """
        seeds = self.board[pit]
        self.board[pit] = 0
        current = pit
        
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
        
        return False  # No extra turns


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
    
    def get_heuristic_move(self, player):
        """Get a move using heuristic rules - faster than full Minimax"""
        possible_moves = self.state.possibleMoves(player)
        
        if not possible_moves:
            return None
        
        # Simple heuristic: prefer moves that give captures
        best_score = -1000
        best_move = possible_moves[0]
        
        for pit in possible_moves:
            score = 0
            
            # Check if this move captures seeds
            seeds = self.state.board[pit]
            current = pit
            
            # Simulate where the last seed would land
            for _ in range(seeds):
                current = self.state.next_pit[current]
                
                # Skip opponent's store
                if player == 'player1' and current == 'store2':
                    continue
                if player == 'player2' and current == 'store1':
                    continue
            
            # Check if last seed would land in player's own empty pit for capture
            if player == 'player1' and current in self.state.player1_pits:
                opp = self.state.opposite[current]
                if self.state.board[opp] > 0:
                    # This move would capture seeds
                    score += 2 + self.state.board[opp] * 0.5
            
            elif player == 'player2' and current in self.state.player2_pits:
                opp = self.state.opposite[current]
                if self.state.board[opp] > 0:
                    # This move would capture seeds
                    score += 2 + self.state.board[opp] * 0.5
            
            # Prefer pits with more seeds (more strategic options)
            score += self.state.board[pit] * 0.1
            
            if score > best_score:
                best_score = score
                best_move = pit
        
        return best_move


class MainMenu:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Mancala Game - Main Menu")
        
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.Font(None, 64)
        self.button_font = pygame.font.Font(None, 36)
        self.info_font = pygame.font.Font(None, 28)
        
        self.buttons = []
        self.create_buttons()
        
    def create_buttons(self):
        button_width = 300
        button_height = 60
        button_y_start = SCREEN_HEIGHT // 2 - 50
        
        # Human vs Computer button
        self.human_vs_computer_btn = Button(
            SCREEN_WIDTH // 2 - button_width // 2,
            button_y_start,
            button_width, button_height,
            "Human vs Computer",
            self.button_font
        )
        
        # Computer vs Computer button
        self.computer_vs_computer_btn = Button(
            SCREEN_WIDTH // 2 - button_width // 2,
            button_y_start + 80,
            button_width, button_height,
            "Computer vs Computer",
            self.button_font
        )
        
        # Quit button
        self.quit_btn = Button(
            SCREEN_WIDTH // 2 - button_width // 2,
            button_y_start + 160,
            button_width, button_height,
            "Quit Game",
            self.button_font
        )
        
        self.buttons = [self.human_vs_computer_btn, self.computer_vs_computer_btn, self.quit_btn]
    
    def draw(self):
        # Draw background
        self.screen.fill(BACKGROUND)
        
        # Draw title
        title = self.title_font.render("MANCALA GAME", True, HIGHLIGHT_COLOR)
        title_rect = title.get_rect(center=(SCREEN_WIDTH//2, 150))
        self.screen.blit(title, title_rect)
        
        # Draw subtitle
        subtitle = self.info_font.render("Adversarial Search Project", True, TEXT_COLOR)
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH//2, 220))
        self.screen.blit(subtitle, subtitle_rect)
        
        # Draw buttons
        for button in self.buttons:
            button.draw(self.screen)
        
        # Draw instructions
        instructions = [
            "Rules:",
            "• Click your pits (A-F) to move seeds",
            "• Seeds move counterclockwise",
            "• Last seed in empty pit captures opposite seeds",
            "• Most seeds in store wins!",
            "• No extra turns for landing in store"
        ]
        
        for i, instruction in enumerate(instructions):
            text = self.info_font.render(instruction, True, (200, 255, 200))
            text_rect = text.get_rect(center=(SCREEN_WIDTH//2, 500 + i * 30))
            self.screen.blit(text, text_rect)
    
    def handle_click(self, pos):
        for button in self.buttons:
            button.update_hover(pos)
        
        if self.human_vs_computer_btn.is_clicked(pos):
            return "human_vs_computer"
        elif self.computer_vs_computer_btn.is_clicked(pos):
            return "computer_vs_computer"
        elif self.quit_btn.is_clicked(pos):
            return "quit"
        return None
    
    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        result = self.handle_click(event.pos)
                        if result == "human_vs_computer":
                            return "human_vs_computer"
                        elif result == "computer_vs_computer":
                            return "computer_vs_computer"
                        elif result == "quit":
                            pygame.quit()
                            sys.exit()
                
                elif event.type == pygame.MOUSEMOTION:
                    for button in self.buttons:
                        button.update_hover(event.pos)
            
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)


class MancalaGUI:
    def __init__(self, mode="human_vs_computer"):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(f"Mancala Game - {mode.replace('_', ' ').title()}")
        
        # Fonts
        self.title_font = pygame.font.Font(None, 48)
        self.normal_font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 28)
        
        # Game state
        self.mode = mode
        self.board = MancalaBoard()
        self.game = Game(self.board, computer_is_player1=(mode == "computer_vs_computer"))
        self.current_player = 'player1'
        self.selected_pit = None
        self.message = ""
        self.message_timer = 0
        self.thinking = False
        self.game_over = False
        self.max_depth = 3
        
        # For computer vs computer mode
        self.auto_mode = (mode == "computer_vs_computer")
        self.move_delay = 500  # ms between moves
        
        # Pit positions
        self.pit_positions = {}
        self.setup_pit_positions()
        
        # Buttons
        self.buttons = []
        self.create_buttons()
    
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
    
    def create_buttons(self):
        button_width = 180
        button_height = 45
        button_y = SCREEN_HEIGHT - 80
        
        # Back to Menu button
        back_x = SCREEN_WIDTH // 2 - button_width - 10
        self.back_button = Button(back_x, button_y, button_width, button_height, 
                                  "Back to Menu", self.normal_font)
        
        # Restart button
        restart_x = SCREEN_WIDTH // 2 + 10
        self.restart_button = Button(restart_x, button_y, button_width, button_height, 
                                     "Restart Game", self.normal_font)
        
        self.buttons = [self.back_button, self.restart_button]
        
        # For computer vs computer mode, add pause/resume button
        if self.mode == "computer_vs_computer":
            pause_x = SCREEN_WIDTH - 200
            self.pause_button = Button(pause_x, 20, 180, 45, "Pause", self.normal_font)
            self.buttons.append(self.pause_button)
    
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
            if label == 'store1':
                store_label = "YOU" if self.mode == "human_vs_computer" else "COMP1"
            else:
                store_label = "COMP" if self.mode == "human_vs_computer" else "COMP2"
                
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
        if self.current_player == 'player1':
            if self.mode == "human_vs_computer":
                player_text = "Current Turn: YOU"
                color = PLAYER1_COLOR
            else:
                player_text = "Current Turn: COMPUTER 1"
                color = PLAYER1_COLOR
        else:
            if self.mode == "human_vs_computer":
                player_text = "Current Turn: COMPUTER"
                color = PLAYER2_COLOR
            else:
                player_text = "Current Turn: COMPUTER 2"
                color = PLAYER2_COLOR
                
        turn_text = self.normal_font.render(player_text, True, color)
        self.screen.blit(turn_text, (SCREEN_WIDTH//2 - turn_text.get_width()//2, 80))
        
        # Draw scores
        score1 = self.board.board['store1']
        score2 = self.board.board['store2']
        if self.mode == "human_vs_computer":
            score_text = f"Score - YOU: {score1}  |  COMPUTER: {score2}"
        else:
            score_text = f"Score - COMP1: {score1}  |  COMP2: {score2}"
        score_surface = self.normal_font.render(score_text, True, TEXT_COLOR)
        self.screen.blit(score_surface, (SCREEN_WIDTH//2 - score_surface.get_width()//2, 120))
        
        # Draw message
        if self.message and self.message_timer > 0:
            message_color = PLAYER1_COLOR if "You" in self.message or "Human" in self.message else PLAYER2_COLOR
            
            message_surface = self.normal_font.render(self.message, True, message_color)
            self.screen.blit(message_surface, 
                           (SCREEN_WIDTH//2 - message_surface.get_width()//2, 
                            SCREEN_HEIGHT - 100))
        
        # Draw thinking indicator
        if self.thinking and self.mode == "human_vs_computer":
            thinking_text = self.normal_font.render("Computer is thinking...", True, PLAYER2_COLOR)
            self.screen.blit(thinking_text, (SCREEN_WIDTH//2 - thinking_text.get_width()//2, SCREEN_HEIGHT - 150))
        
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
        if self.mode == "human_vs_computer":
            player1_label = self.normal_font.render("YOUR PITS (A-F)", True, PLAYER1_COLOR)
            player2_label = self.normal_font.render("COMPUTER PITS (G-L)", True, PLAYER2_COLOR)
        else:
            player1_label = self.normal_font.render("COMPUTER 1 PITS (A-F)", True, PLAYER1_COLOR)
            player2_label = self.normal_font.render("COMPUTER 2 PITS (G-L)", True, PLAYER2_COLOR)
        
        self.screen.blit(player1_label, (SCREEN_WIDTH//2 - player1_label.get_width()//2, SCREEN_HEIGHT//2 + 220))
        self.screen.blit(player2_label, (SCREEN_WIDTH//2 - player2_label.get_width()//2, SCREEN_HEIGHT//2 - 240))
        
        # Draw buttons
        for button in self.buttons:
            button.draw(self.screen)
        
        # Draw game over message
        if self.game_over:
            winner, score1, score2 = self.game.findWinner()
            
            # Create semi-transparent overlay
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            
            # Determine winner text and color
            if winner == 'player1':
                if self.mode == "human_vs_computer":
                    result_text = "YOU WIN!"
                    color = PLAYER1_COLOR
                else:
                    result_text = "COMPUTER 1 WINS!"
                    color = PLAYER1_COLOR
            elif winner == 'player2':
                if self.mode == "human_vs_computer":
                    result_text = "COMPUTER WINS!"
                    color = PLAYER2_COLOR
                else:
                    result_text = "COMPUTER 2 WINS!"
                    color = PLAYER2_COLOR
            else:
                result_text = "IT'S A TIE!"
                color = HIGHLIGHT_COLOR
            
            # Draw game over text
            game_over_surface = self.title_font.render("GAME OVER", True, HIGHLIGHT_COLOR)
            game_over_rect = game_over_surface.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 60))
            self.screen.blit(game_over_surface, game_over_rect)
            
            result_surface = self.title_font.render(result_text, True, color)
            result_rect = result_surface.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
            self.screen.blit(result_surface, result_rect)
            
            score_text = f"Final Score: {score1} - {score2}"
            score_surface = self.normal_font.render(score_text, True, TEXT_COLOR)
            score_rect = score_surface.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
            self.screen.blit(score_surface, score_rect)
    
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
        # Handle button clicks first
        for button in self.buttons:
            button.update_hover(pos)
        
        if self.back_button.is_clicked(pos):
            return "back_to_menu"
        elif self.restart_button.is_clicked(pos):
            self.restart_game()
            return "restart"
        
        # Pause/Resume button for computer vs computer mode
        if self.mode == "computer_vs_computer" and self.pause_button.is_clicked(pos):
            self.auto_mode = not self.auto_mode
            self.pause_button.text = "Pause" if self.auto_mode else "Resume"
            return "toggle_pause"
        
        # If game is over, only buttons work
        if self.game_over:
            return None
            
        # If computer vs computer mode is running, ignore pit clicks
        if self.mode == "computer_vs_computer" and self.auto_mode:
            return None
            
        # If computer is thinking, ignore clicks
        if self.thinking:
            return None
            
        # Check if it's human's turn (only in human vs computer mode)
        if (self.mode == "human_vs_computer" and 
            self.current_player != 'player1'):
            return None
            
        # Check pit clicks for human player
        if self.mode == "human_vs_computer":
            pit = self.get_pit_at_pos(pos)
            
            if pit and pit in self.board.possibleMoves('player1'):
                self.selected_pit = pit
                
                # Do the move
                self.board.doMove('player1', pit)
                
                self.current_player = 'player2'
                self.set_message(f"You moved from {pit}. Computer's turn...", 1500)
                
                # Check if game is over
                if self.game.gameOver():
                    self.game_over = True
                
                self.selected_pit = None
                
                return "human_move"
        
        return None
    
    def computer_move(self):
        """Make computer move using improved algorithm"""
        if self.thinking or self.current_player != 'player2' or self.game_over:
            return
        
        self.thinking = True
        
        # Get computer's move - use heuristic for faster gameplay
        if self.mode == "computer_vs_computer":
            # Use fast heuristic for computer vs computer mode
            best_pit = self.game.get_heuristic_move('player2')
        else:
            # Use Minimax for human vs computer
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
            self.board.doMove('player2', best_pit)
            
            self.current_player = 'player1'
            if self.mode == "human_vs_computer":
                self.set_message(f"Computer moved from {best_pit}. Your turn!", 1500)
            else:
                self.set_message(f"Computer 2 moved from {best_pit}. Computer 1's turn!", 1500)
            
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
                
                # Execute the move (no extra turns in our rules)
                child_game.state.doMove(game.playerSide[player], pit)
                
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
                
                # Execute the move (no extra turns in our rules)
                child_game.state.doMove(game.playerSide[player], pit)
                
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
    
    def restart_game(self):
        """Reset the game to initial state"""
        self.board = MancalaBoard()
        self.game = Game(self.board, computer_is_player1=(self.mode == "computer_vs_computer"))
        self.current_player = 'player1'
        self.selected_pit = None
        self.message = "Game restarted!"
        self.message_timer = 2000
        self.thinking = False
        self.game_over = False
        self.auto_mode = (self.mode == "computer_vs_computer")
    
    def update(self):
        """Update game state"""
        # Update message timer
        if self.message_timer > 0:
            self.message_timer -= 1
        
        # Handle computer move in human vs computer mode
        if (self.mode == "human_vs_computer" and 
            not self.thinking and 
            self.current_player == 'player2' and 
            not self.game_over):
            
            # Small delay for visual feedback
            pygame.time.delay(500)
            self.computer_move()
        
        # Handle automatic moves in computer vs computer mode
        elif (self.mode == "computer_vs_computer" and 
              self.auto_mode and 
              not self.thinking and 
              not self.game_over):
            
            # Determine which computer's turn it is
            if self.current_player == 'player1':
                # Computer 1's turn
                best_pit = self.game.get_heuristic_move('player1')
                if best_pit:
                    self.board.doMove('player1', best_pit)
                    self.set_message(f"Computer 1 moved from {best_pit}", 1000)
                    self.current_player = 'player2'
            else:
                # Computer 2's turn
                best_pit = self.game.get_heuristic_move('player2')
                if best_pit:
                    self.board.doMove('player2', best_pit)
                    self.set_message(f"Computer 2 moved from {best_pit}", 1000)
                    self.current_player = 'player1'
            
            # Check if game is over
            if self.game.gameOver():
                self.game_over = True
    
    def run(self):
        """Main game loop"""
        clock = pygame.time.Clock()
        
        # Start automatic play for computer vs computer mode
        if self.mode == "computer_vs_computer":
            self.auto_mode = True
            self.message = "Computer vs Computer mode started!"
            self.message_timer = 2000
        
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    return "quit"
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        result = self.handle_click(event.pos)
                        if result == "back_to_menu":
                            return "back_to_menu"
                
                elif event.type == pygame.MOUSEMOTION:
                    # Update button hover states
                    for button in self.buttons:
                        button.update_hover(event.pos)
            
            # Update game state
            self.update()
            
            # Draw everything
            self.draw_board()
            
            pygame.display.flip()
            clock.tick(60)
        
        return "quit"


def main():
    """Main function"""
    print("Starting Mancala Game...")
    print("\nFeatures:")
    print("- Human vs Computer mode")
    print("- Computer vs Computer mode (fast AI)")
    print("- No extra turns for landing in store")
    print("- Capture rule still applies")
    
    # Initialize Pygame
    pygame.init()
    
    while True:
        # Show main menu
        menu = MainMenu()
        mode = menu.run()
        
        if mode == "quit":
            pygame.quit()
            sys.exit()
        
        # Start the selected game
        game = MancalaGUI(mode)
        result = game.run()
        
        if result == "quit":
            pygame.quit()
            sys.exit()
        # If back_to_menu, loop continues to show menu again


if __name__ == "__main__":
    main()