from __future__ import annotations
import sys
import time
import pygame

from .constants import WIDTH, HEIGHT, FPS, BLACK, WHITE, LIVES, RED, PINK, CYAN, ORANGE
from . import maze
from .entities import Pacman, Ghost, draw_pellets


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Pacman (Minimal)")
    clock = pygame.time.Clock()

    pac_start, ghost_starts = maze.starts()
    pellets = maze.pellets()
    pac = Pacman(pac_start)
    ghost_colors = [RED, PINK, CYAN, ORANGE]
    if not ghost_starts:
        ghost_starts = [pac_start]
    ghosts = [Ghost(ghost_starts[i % len(ghost_starts)], color=ghost_colors[i]) for i in range(4)]

    lives = LIVES
    font = pygame.font.SysFont(None, 20)

    running = True
    last = time.perf_counter()
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        keys = pygame.key.get_pressed()
        pac.handle_input(keys)

        now = time.perf_counter()
        dt = now - last
        last = now

        pac.update(dt * 60.0, pellets)  # scale so speed is approximately tiles/sec
        for g in ghosts:
            g.update(dt * 60.0, (pac.x, pac.y))

        # collisions
        for g in ghosts:
            if g.collides_with(pac):
                lives -= 1
                # reset positions
                pac = Pacman(pac_start)
                ghosts = [Ghost(ghost_starts[i % len(ghost_starts)], color=ghost_colors[i]) for i in range(4)]
                break

        # render
        screen.fill(BLACK)
        maze.draw_maze(screen)
        draw_pellets(screen, pellets)
        pac.draw(screen)
        for g in ghosts:
            g.draw(screen)

        hud = font.render(f"Score: {pac.score}   Lives: {lives}", True, WHITE)
        screen.blit(hud, (5, HEIGHT - 16))

        if lives <= 0 or not pellets:
            msg = "YOU WIN!" if not pellets else "GAME OVER"
            over = font.render(msg + "  Press ESC to quit", True, WHITE)
            screen.blit(over, (WIDTH // 2 - 80, HEIGHT // 2))
            pygame.display.flip()
            # wait for ESC or window close
            waiting = True
            while waiting:
                for e in pygame.event.get():
                    if e.type == pygame.QUIT:
                        waiting = False
                        running = False
                    elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                        waiting = False
                        running = False
                clock.tick(30)
            continue

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
