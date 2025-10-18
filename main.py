import copy
import math
import os
import random
import sys
import time

import pygame

os.environ['SDL_AUDIODRIVER'] = 'dsp'  # Displays annoying info in console if this isn't here


# Base class for game objects
class Obj:
    # Object properties initialization
    def __init__(self):
        self.x = 0  # X position
        self.y = 0  # Y position
        self.xv = 0  # X velocity
        self.yv = 0  # Y velocity
        self.gravity = 0  # Gravity effect on object
        self.width = 50  # Object width
        self.height = 50  # Object height
        self.color = (255, 255, 255)  # Object color (white)
        self.hitbox = pygame.Rect(self.x, self.y, self.width, self.height)  # Object hitbox for collision detection

    # Methods to update object's position and draw it on the screen
    def setx(self, x): self.x = x

    def sety(self, y): self.y = y

    def movex(self, x): self.setx(self.getx() + x)

    def movey(self, y): self.sety(self.gety() + y)

    def getx(self): return self.x

    def gety(self): return self.y

    def draw(self): pygame.draw.rect(screen, self.color, self.hitbox)

    def update_pos(self):
        self.yv += self.gravity
        self.movex(self.xv)
        self.movey(self.yv)
        self.hitbox = pygame.Rect(self.x, self.y, self.width, self.height)


# Pipe class inheriting from Obj, represents obstacles
class Pipe(Obj):
    def __init__(self, x):
        super().__init__()
        self.x = x  # Initial X position for the pipe
        self.gap = 150  # Gap height between top and bottom pipes
        self.width = 50  # Pipe width
        self.height = height  # Pipe height, spans from top to bottom of the screen
        self.color = (0, 128, 0)  # Pipe color (dark green)
        self.top = pygame.Rect(self.x, self.y - self.height - self.gap, self.width, self.height)
        self.bottom = pygame.Rect(self.x, self.y, self.width, self.height)
        self.reset_pipe()  # Initialize pipe position and velocity

    # Methods specific to pipe behavior and collision detection
    def reset_pipe(self):
        self.y = random.randrange(20 + self.gap, height - 20)
        self.xv = -2 * speed  # Move pipes leftward
        self.update_bounds()

    def draw(self):  # Draws the pipe to the screen
        pygame.draw.rect(screen, self.color, self.top)
        pygame.draw.rect(screen, self.color, self.bottom)

    def update_bounds(self):
        self.top = pygame.Rect(self.x, self.y - self.height - self.gap, self.width, self.height)
        self.bottom = pygame.Rect(self.x, self.y, self.width, self.height)

    def update_pos(self):
        if self.x + self.width < 0:  # Reset pipe when it moves off-screen
            global SCORE
            SCORE += 1  # Increment score when a pipe is passed
            self.x = random.randrange(width + 50, width + 150)
            self.reset_pipe()
        super().update_pos()
        self.update_bounds()

    def collide(self, hitbox):  # Checks if a bird collided with the pipe
        return hitbox.colliderect(self.top) or hitbox.colliderect(self.bottom)


# Bird class inheriting from Obj, represents the player or AI-controlled character
class Bird(Obj):
    def __init__(self, x, y, net=None):
        super().__init__()
        self.x = x  # X position
        self.y = y  # Y position
        self.height = 25  # Height
        self.width = 25  # Widthf
        self.gravity = 0.5 * speed  # Gravity effect on the bird
        self.color = (255, 0, 0)  # Bird color (red)
        self.jumpStrength = -9 * speed  # Upward velocity on jump
        self.ai = AI(net)  # Associate an AI with the bird
        self.alive = True  # Is the bird alive?
        self.score = 0  # Score for this bird
        self.pipes = 0  # Number of pipes navigated by this bird

    # Bird-specific methods for jumping and updating position
    def jump(self):
        self.yv = self.jumpStrength

    def update_pos(self):
        self.score = t  # Use global timer as score
        self.pipes = SCORE  # Track number of pipes passed
        super().update_pos()  # Update position based on velocity and gravity

    def check_alive(self, pipes):
        if self.y < 0 or self.y > height:
            self.alive = False  # Die if out of bounds
        for pipe in pipes:  # Check collision with each pipe
            if pipe.collide(self.hitbox):
                self.alive = False

    def update(self, pipes):
        self.update_pos()
        self.check_alive(pipes)

    def jump_ai(self, pipe_pos):
        # Generate input for AI based on bird's state and pipes
        pos = [self.y, self.yv] + pipe_pos
        for i in range(4 - len(pos)):
            pos.append(0)  # Pad input if needed
        return self.ai.run(*pos)  # Decide whether to jump based on AI


# Sigmoid function used in AI calculations
def sig(x):
    try:
        return 1 / (1 + math.exp(-x))
    except OverflowError:
        return 0


# AI class for controlling the bird
class AI:
    def __init__(self, net=None):
        # Initialize AI neural network layers
        self.n1 = [0 for _ in range(inputs)]  # Input layer
        self.n2 = [0 for _ in range(nodes)]  # Hidden layer
        self.n3 = [0 for _ in range(outputs)]  # Output layer
        if net is None:  # Randomize weights if no network is provided
            # stddev1 = (2.0 / inputs) ** 0.5  # Standard deviation for He initialization
            self.w1 = [[random.uniform(-1, 1) for _ in range(inputs)] for _ in range(nodes)]
            # stddev2 = (2.0 / nodes) ** 0.5
            self.w2 = [[random.uniform(-1, 1) for _ in range(nodes)] for _ in range(outputs)]
        else:
            self.w1 = net.w1  # Use provided network weights
            self.w2 = net.w2

    # Methods for running the AI, making decisions, and adjusting weights
    def run(self, y, yv, x1, y1):
        # Generate AI decision based on current state
        inpts = [y, yv, x1, y1]
        for i, n in enumerate(inpts):
            self.n1[i] = n
        for i, n in enumerate(self.n2):
            v = 0
            for j, w in enumerate(self.w1[i]):
                v += w * self.n1[j]
            self.n2[i] = sig(v)
        for i, n in enumerate(self.n3):
            v = 0
            for j, w in enumerate(self.w2[i]):
                v += w * self.n2[j]
            self.n3[i] = sig(v)
        return self.n3[0] > 0.5  # Jump if output is greater than 0.5

    def mutate(self, score=0):
        # Adjust weights based on performance
        for i, ws in enumerate(self.w1):
            for j, w in enumerate(ws):
                self.w1[i][j] = 2 * sig(w + random.uniform(-1.0, 1.0) * 10 ** -score) - 1
        for i, ws in enumerate(self.w2):
            for j, w in enumerate(ws):
                self.w2[i][j] = 2 * sig(w + random.uniform(-1.0, 1.0) * 10 ** -score) - 1

    def crossover(self, other):
        # Mix weights with another AI (more likely to be a better AI)
        for i, ws in enumerate(self.w1):
            for j, w in enumerate(ws):
                self.w1[i][j] = random.uniform(w, other.w1[i][j])
        for i, ws in enumerate(self.w2):
            for j, w in enumerate(ws):
                self.w2[i][j] = random.uniform(w, other.w2[i][j])


def choose(freq):
    c = random.randrange(0, freq[-1])
    for i, v in enumerate(freq):
        if v > c:
            return i


# Pygame initialization and game window setup
pygame.init()
size = width, height = 480, 480  # Window dimensions
screen = pygame.display.set_mode(size)
pygame.font.init()  # Initialize font module
font = pygame.font.Font(None, 36)  # Default font for displaying text
clock = pygame.time.Clock()  # Clock for controlling frame rate
inputs = 4  # Number of input signals to AI
nodes = 5  # Number of nodes in the hidden layer of AI
outputs = 1  # Number of output signals from AI

speed = 1
t = 0
SCORE = 0


def main():
    global speed
    global t
    global SCORE
    # Main game setup and loop
    n_ais = 100  # Number of AIs to simulate
    # nCont = 1  # Number of AIs to continue to the next generation (not currently used)
    # alive = True  # Global alive flag (not currently used)
    # fpss = []  # FPS storage for performance tracking (not currently used)
    ais = [None for _ in range(n_ais)]  # List of AI instances
    wait = 1_000  # Initial wait time for simulation start
    use_pipes = True  # Flag to control pipe usage in the game
    b = True  # Flag for random bird start positions
    infinite = True  # Flag for infinite game mode
    speed = 1
    t = 0

    # Game loop for updating positions, handling events, and drawing objects
    # LI = 0  # Last iteration counter (not currently used)
    generation = 0  # Iteration counter
    n = 0  # Generation counter
    while True:
        try:
            # Initialize birds with or without random Y positions based on the 'b' flag
            if b:
                birds = [Bird(50, random.randrange(50, height + 50), ai) for i, ai in enumerate(ais)]
            else:
                birds = [Bird(50, height / 2, ai) for i, ai in enumerate(ais)]

            # Initialize pipes based on the 'use_pipes' flag
            if use_pipes:
                pipes = [Pipe(width + 100)]
            else:
                pipes = []

            # Reset counters and flags for the current iteration
            alives = 0
            SCORE = 0
            t = 0
            while alives < n_ais:
                t += 1  # Increment time counter
                # End simulation after 1000 time steps if 'infinite' flag is not set
                if t > 1000 and not infinite:
                    for bird in birds:
                        bird.alive = False

                # Control game speed based on 'wait' flag
                if generation < wait:
                    clock.tick(9_999_999)
                else:
                    clock.tick(120 / speed)

                # Event handling for game exit, mode switches, and bird resets
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        sys.exit()
                    elif event.type == pygame.MOUSEBUTTONDOWN:
                        if wait != 0:
                            wait = 0
                        elif not b:
                            print("Random")
                            b = True
                        elif not use_pipes:
                            print("Pipes")
                            use_pipes = True
                            for bird in birds:
                                bird.alive = False
                        elif not infinite:
                            print("Infinite")
                            infinite = True
                        elif wait == 0:
                            wait = 9_999_999
                        else:
                            wait = 0
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                        for bird in birds:
                            bird.alive = False

                # Drawing and updating game objects
                if generation > wait:
                    screen.fill((16, 64, 128))  # Clear screen

                pipe_pos = []  # List for storing pipe positions
                alives = 0  # Counter for alive birds
                for pipe in pipes:
                    pipe.update_pos()  # Update and draw pipes
                    if generation > wait:
                        pipe.draw()
                    pipe_pos.append(pipe.x)
                    pipe_pos.append(pipe.y)
                for bird in birds:
                    # Make AI-controlled jump decisions
                    if bird.alive:
                        if pipe_pos == [] and bird.jump_ai([0, 0]):
                            bird.jump()
                        elif bird.jump_ai(pipe_pos):
                            bird.jump()
                        bird.update(pipes)  # Update bird position
                        if generation > wait:
                            bird.draw()
                    else:
                        alives += 1
                if generation > wait:
                    # Display score and alive bird count
                    score_text = font.render(f'{SCORE, alives}', True, (255, 255, 255))
                    screen.blit(score_text, (width / 2, 25))
                    pygame.display.flip()  # Update display

                # End the current simulation run if all birds are dead
            # hs = 0  # High score (not currently used)
            ai = 0  # High score AI (not currently used)
            scores = []  # List for storing scores and AI instances

            # Collect scores and AIs for the current generation
            for bird in birds:
                scores.append([bird.score, bird.ai, bird.pipes])
            scores.sort(key=lambda score: score[0], reverse=True)  # Sort scores in descending order
            x = 0
            freq = []
            for i, (frames, ai, ps) in enumerate(scores):
                x += frames
                freq.append(x)
            ais = [ai for _ in range(n_ais)]  # Reset AI list
            try:
                # Select and mutate the top 10 AIs for the next generation
                for i, (a, v, pp) in enumerate(scores):
                    if i < 10:
                        for j in range(10):
                            c = copy.deepcopy(v)  # Clone the AI instance
                            if j > 0:
                                c = copy.deepcopy(scores[choose(freq)][1])
                                c.crossover(scores[choose(freq)][1])
                                c.mutate(pp)  # Mutate the AI based on performance
                            ais[i * 10 + j] = c  # Update the AI list with the new instance
            except Exception as e:
                print(e)  # Print any errors during the mutation process

            # Reset or advance the simulation based on conditions
            if t > 250:
                n += 1
                if SCORE > 1:
                    print(f'Score: {SCORE}')
                    print(f'Generation: {generation}')
                    print()
                if n > 100:  # Reset flags and advance the simulation mode after 100 generations
                    n = 0
                    if not b:
                        b = True
                    elif not use_pipes:
                        use_pipes = True
                    elif not infinite:
                        infinite = True
                    else:
                        wait = 0
                # LI = generation
            generation += 1
            if generation % 100 == 0:
                print(f'Generation: {generation}')  # Print generation marker every 100 iterations
        except KeyboardInterrupt:
            print(KeyboardInterrupt)
            wait = 0
            if wait == 0:
                print(time.time() - t)  # Print the total simulation time upon exit
                sys.exit()  # Exit if the wait flag is cleared

if __name__ == "__main__":
    main()


# Summary of AI inputs and outputs for reference

# The phases are bad for the AI. When you take them out, the AI performs much better and much more quickly.
#
# Phases of genetic algorithm:
# 1. It just tries to fly for as long as possible
# 2. It does the same, except the starting y is random
# 3. Pipes are now introduced, it tries to get as many points
# 4. Same, but the time isn't limited to 1000 frames
# 5. Displays result
#
#
# Inputs for AI:
# y pos
# y vel
# pipe x pos
# pipe y pos
#
# Outputs for AI:
# jump (if > 0.5, jump)

# Comment for seeing code
