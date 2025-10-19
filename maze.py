from __future__ import annotations
from typing import List, Tuple, Set
import pygame

from .constants import TILE_SIZE, GRID_W, GRID_H, BLUE, WHITE

# Legend:
#   # wall
#   . pellet
#   P pacman start
#   G ghost start
#   space empty path
MAZE_LAYOUT = [
    "############################",
    "#............##............#",
    "#.####.#####.##.#####.####.#",
    "#G####.#####.##.#####.####G#",
    "#.####.#####.##.#####.####.#",
    "#..........................#",
    "#.####.##.########.##.####.#",
    "#.####.##.########.##.####.#",
    "#......##....##....##......#",
    "######.##### ## #####.######",
    "     #.##### ## #####.#     ",
    "     #.##          ##.#     ",
    "     #.## ###PP### ##.#     ",
    "######.## #      # ##.######",
    "      .   #      #   .      ",
    "######.## #      # ##.######",
    "     #.## ######## ##.#     ",
    "     #.##          ##.#     ",
    "     #.## ######## ##.#     ",
    "######.## ######## ##.######",
    "#............##............#",
    "#.####.#####.##.#####.####.#",
    "#G..##................##..G#",
    "###.##.##.########.##.##.###",
    "#......##....##....##......#",
    "#.##########.##.##########.#",
    "#..........................#",
    "############################",
    "                            ",
    "                            ",
]

# Normalize rows to exactly GRID_W and height to GRID_H to avoid mismatches
MAZE_LAYOUT = [
    (row[:GRID_W] if len(row) >= GRID_W else row.ljust(GRID_W))
    for row in MAZE_LAYOUT
]
if len(MAZE_LAYOUT) > GRID_H:
    MAZE_LAYOUT = MAZE_LAYOUT[:GRID_H]
elif len(MAZE_LAYOUT) < GRID_H:
    MAZE_LAYOUT += [" " * GRID_W] * (GRID_H - len(MAZE_LAYOUT))

assert len(MAZE_LAYOUT) == GRID_H and all(len(row) == GRID_W for row in MAZE_LAYOUT), (
    "Maze layout must match GRID_W x GRID_H"
)


def tile_to_px(tx: int, ty: int) -> Tuple[int, int]:
    return tx * TILE_SIZE, ty * TILE_SIZE


def is_wall(tx: int, ty: int) -> bool:
    if tx < 0 or tx >= GRID_W or ty < 0 or ty >= GRID_H:
        return True
    return MAZE_LAYOUT[ty][tx] == "#"


def pellets() -> Set[Tuple[int, int]]:
    pts: Set[Tuple[int, int]] = set()
    for y, row in enumerate(MAZE_LAYOUT):
        for x, ch in enumerate(row):
            if ch == ".":
                pts.add((x, y))
    return pts


def starts() -> Tuple[Tuple[int, int], List[Tuple[int, int]]]:
    def has_open_neighbor(x: int, y: int) -> bool:
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            ntx, nty = wrap_tx(x + dx), y + dy
            if not is_wall(ntx, nty):
                return True
        return False

    p_candidates: List[Tuple[int, int]] = []
    ghosts: List[Tuple[int, int]] = []
    for y, row in enumerate(MAZE_LAYOUT):
        for x, ch in enumerate(row):
            if ch == "P":
                p_candidates.append((x, y))
            elif ch == "G":
                ghosts.append((x, y))

    # choose a P with at least one open neighbor
    p: Tuple[int, int] = (1, 1)
    for cand in p_candidates:
        if has_open_neighbor(*cand):
            p = cand
            break
    # if none valid, keep default (1,1) which is open in our map
    return p, ghosts


def draw_maze(surface: pygame.Surface) -> None:
    # Draw walls
    for y, row in enumerate(MAZE_LAYOUT):
        for x, ch in enumerate(row):
            if ch == "#":
                rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                pygame.draw.rect(surface, BLUE, rect)
    # Optional: grid pellets drawn in entities to allow hide when eaten
    # Draw side borders for blank rows (tunnels visual kept as spaces)
    for y, row in enumerate(MAZE_LAYOUT):
        for x, ch in enumerate(row):
            if ch == " ":
                # lightly draw background guides (optional)
                pass


def wrap_tx(tx: int) -> int:
    # Wrap around horizontally for tunnels
    if tx < 0:
        return GRID_W - 1
    if tx >= GRID_W:
        return 0
    return tx
