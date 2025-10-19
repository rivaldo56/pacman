from __future__ import annotations
import random
from typing import Tuple, Set, List
import pygame

from .constants import (
    TILE_SIZE,
    GRID_W,
    GRID_H,
    YELLOW,
    WHITE,
    PINK,
    PACMAN_SPEED,
    GHOST_SPEED,
    PELLET_SCORE,
)
from . import maze

Vec2 = Tuple[float, float]
GridPos = Tuple[int, int]


def grid_from_px(px: float, py: float) -> GridPos:
    return int(px // TILE_SIZE), int(py // TILE_SIZE)


def center_of_tile(tx: int, ty: int) -> Vec2:
    return tx * TILE_SIZE + TILE_SIZE / 2, ty * TILE_SIZE + TILE_SIZE / 2


class Pacman:
    def __init__(self, start_tile: GridPos):
        cx, cy = center_of_tile(*start_tile)
        self.x = cx
        self.y = cy
        self.dir: GridPos = (0, 0)
        self.wish_dir: GridPos = (0, 0)
        self.radius = TILE_SIZE * 0.45
        self.score = 0
        self.anim_t = 0.0  # for mouth animation

    def handle_input(self, keys: pygame.key.ScancodeWrapper):
        if keys[pygame.K_LEFT]:
            self.wish_dir = (-1, 0)
        elif keys[pygame.K_RIGHT]:
            self.wish_dir = (1, 0)
        elif keys[pygame.K_UP]:
            self.wish_dir = (0, -1)
        elif keys[pygame.K_DOWN]:
            self.wish_dir = (0, 1)

    def _can_move_dir(self, d: GridPos) -> bool:
        tx, ty = grid_from_px(self.x, self.y)
        # only allow turning near tile center
        cx, cy = center_of_tile(tx, ty)
        if abs(self.x - cx) > 4 or abs(self.y - cy) > 4:
            return False
        ntx, nty = tx + d[0], ty + d[1]
        ntx = maze.wrap_tx(ntx)
        return not maze.is_wall(ntx, nty)

    def update(self, dt: float, pellets: Set[GridPos]):
        # handle turning if possible
        if self.wish_dir != self.dir and self._can_move_dir(self.wish_dir):
            self.dir = self.wish_dir
            # snap to center when turning
            tx, ty = grid_from_px(self.x, self.y)
            cx, cy = center_of_tile(tx, ty)
            self.x, self.y = cx, cy
        # wall collision
        tx, ty = grid_from_px(self.x, self.y)
        nx = self.x + self.dir[0] * PACMAN_SPEED * dt
        ny = self.y + self.dir[1] * PACMAN_SPEED * dt
        next_tx, next_ty = grid_from_px(nx, ny)
        if self.dir[0] != 0:
            next_tx = maze.wrap_tx(next_tx)
        # check wall ahead using precise tile boundary when crossing tile center
        # move
        self.x, self.y = nx, ny
        # wrap horizontally if beyond bounds
        if self.x < 0:
            self.x = GRID_W * TILE_SIZE - 1
        elif self.x >= GRID_W * TILE_SIZE:
            self.x = 0
        # block if hit wall (simple snap back)
        if maze.is_wall(next_tx, next_ty):
            # snap back to center
            cx, cy = center_of_tile(tx, ty)
            self.x, self.y = cx, cy
            self.dir = (0, 0)
        # eat pellet
        ctx, cty = grid_from_px(self.x, self.y)
        if (ctx, cty) in pellets:
            pellets.remove((ctx, cty))
            self.score += PELLET_SCORE
        # animate mouth
        self.anim_t += dt

    def draw(self, surf: pygame.Surface):
        # mouth animation between 10 and 40 degrees
        import math
        mouth_phase = (math.sin(self.anim_t * 0.3) + 1) / 2  # 0..1
        mouth_deg = 10 + mouth_phase * 40
        # direction angle
        angle_map = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}
        base_angle = angle_map.get(self.dir, 0)
        # draw body
        center = (int(self.x), int(self.y))
        r = int(self.radius)
        pygame.draw.circle(surf, YELLOW, center, r)
        # cut mouth by drawing a black wedge
        start_angle = math.radians(base_angle - mouth_deg)
        end_angle = math.radians(base_angle + mouth_deg)
        # compute mouth triangle points
        p1 = center
        p2 = (int(self.x + r * math.cos(start_angle)), int(self.y - r * math.sin(start_angle)))
        p3 = (int(self.x + r * math.cos(end_angle)), int(self.y - r * math.sin(end_angle)))
        pygame.draw.polygon(surf, (0, 0, 0), [p1, p2, p3])
        # eyes
        eye_offset = {
            (1, 0): (r * 0.25, -r * 0.35),
            (-1, 0): (-r * 0.25, -r * 0.35),
            (0, -1): (-r * 0.25, -r * 0.25),
            (0, 1): (-r * 0.25, -r * 0.25),
        }.get(self.dir, (r * 0.25, -r * 0.35))
        ex = int(self.x + eye_offset[0])
        ey = int(self.y + eye_offset[1])
        pygame.draw.circle(surf, WHITE, (ex, ey), max(2, int(r * 0.18)))
        pygame.draw.circle(surf, (40, 40, 120), (ex, ey), max(1, int(r * 0.08)))


class Ghost:
    def __init__(self, start_tile: GridPos, color=PINK):
        cx, cy = center_of_tile(*start_tile)
        self.x = cx
        self.y = cy
        self.color = color
        self.dir: GridPos = (0, 0)
        self.radius = TILE_SIZE * 0.45
        self.scatter_timer = 0.0

    def _valid_dirs(self, tx: int, ty: int) -> List[GridPos]:
        dirs = []
        for d in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            ntx, nty = maze.wrap_tx(tx + d[0]), ty + d[1]
            if not maze.is_wall(ntx, nty):
                dirs.append(d)
        return dirs

    def update(self, dt: float, target_px: Vec2):
        tx, ty = grid_from_px(self.x, self.y)
        cx, cy = center_of_tile(tx, ty)
        at_center = abs(self.x - cx) <= 2 and abs(self.y - cy) <= 2
        if at_center:
            options = self._valid_dirs(tx, ty)
            # don't reverse unless dead end
            rev = (-self.dir[0], -self.dir[1])
            if len(options) > 1 and rev in options:
                options.remove(rev)
            # pick direction biased toward target
            if options:
                best = options[0]
                best_dist = 1e9
                for d in options:
                    ntx, nty = maze.wrap_tx(tx + d[0]), ty + d[1]
                    px, py = center_of_tile(ntx, nty)
                    dist = (px - target_px[0]) ** 2 + (py - target_px[1]) ** 2
                    if dist < best_dist:
                        best_dist, best = dist, d
                self.dir = best
            self.x, self.y = cx, cy
        # move
        self.x += self.dir[0] * GHOST_SPEED * dt
        self.y += self.dir[1] * GHOST_SPEED * dt
        # wrap
        if self.x < 0:
            self.x = GRID_W * TILE_SIZE - 1
        elif self.x >= GRID_W * TILE_SIZE:
            self.x = 0

    def draw(self, surf: pygame.Surface):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), int(self.radius))

    def collides_with(self, pac: Pacman) -> bool:
        dx = self.x - pac.x
        dy = self.y - pac.y
        r = self.radius + pac.radius - 2
        return dx * dx + dy * dy <= r * r


def draw_pellets(surf: pygame.Surface, pellets: Set[GridPos]):
    for (tx, ty) in pellets:
        cx, cy = center_of_tile(tx, ty)
        pygame.draw.circle(surf, WHITE, (int(cx), int(cy)), max(2, int(TILE_SIZE * 0.12)))
