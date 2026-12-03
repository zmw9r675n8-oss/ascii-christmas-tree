import math
import random

import pygame


WIDTH, HEIGHT = 900, 900
CELL_W, CELL_H = 7, 9            # size of one character cell in pixels
COLS, ROWS = WIDTH // CELL_W, HEIGHT // CELL_H
FPS = 30
ROT_SPEED = 0.6                  # radians per second
CHARS = ".:-=+*#%@"              # dark -> bright

random.seed(7)



def tree_radius(y):
    """Radius of the cone at height y, with layered 'tiers' of branches."""
    t = y / 1.6
    tiers = 5
    tier_pos = (t * tiers) % 1.0            # 0 at tier bottom, 1 at tier top
    return (1 - t) * 0.75 * (0.75 + 0.35 * (1 - tier_pos))


def make_tree(n=9000):
    pts = []
    for _ in range(n):
        y = random.uniform(0.05, 1.55)
        r = tree_radius(y) * random.uniform(0.85, 1.0)
        a = random.uniform(0, 2 * math.pi)
        g = random.randint(110, 200)
        pts.append((r * math.cos(a), y, r * math.sin(a), (20, g, 40)))
    return pts


def make_base(n=4000):
    pts = []
    for _ in range(n):
        r = math.sqrt(random.random()) * 1.15
        a = random.uniform(0, 2 * math.pi)
        c = random.randint(170, 235)
        pts.append((r * math.cos(a), 0.0, r * math.sin(a), (c, c, c + 15)))
    return pts


def make_garland(n=2500):
    pts = []
    turns = 4.5
    for i in range(n):
        t = i / n
        y = 0.15 + t * 1.3
        a = t * turns * 2 * math.pi
        r = tree_radius(y) + 0.02
        pts.append((r * math.cos(a), y + 0.03 * math.sin(a * 3), r * math.sin(a),
                    (220, 40, 40)))
    return pts


def make_ornaments(count=45):
    colours = [(230, 50, 50), (240, 200, 60), (60, 120, 240), (240, 150, 200),
               (200, 200, 210)]
    pts = []
    for _ in range(count):
        y = random.uniform(0.15, 1.35)
        a = random.uniform(0, 2 * math.pi)
        r = tree_radius(y) + 0.03
        cx, cz = r * math.cos(a), r * math.sin(a)
        col = random.choice(colours)
        for _ in range(60):                     # small sphere of points
            u, v = random.uniform(0, 2 * math.pi), random.uniform(-1, 1)
            s = math.sqrt(1 - v * v) * 0.055
            pts.append((cx + s * math.cos(u), y + v * 0.055, cz + s * math.sin(u), col))
    return pts


def make_star():
    pts = []
    for i in range(500):
        a = random.uniform(0, 2 * math.pi)
        spike = 0.5 + 0.5 * abs(math.cos(a * 2.5))   # 5-pointed shape
        r = random.random() * 0.16 * spike
        pts.append((r * math.cos(a) * 0.3, 1.65 + r * math.sin(a), r * math.cos(a),
                    (255, 215, 60)))
    return pts


def make_box(cx, cz, size, colour, ribbon):
    pts = []
    s = size / 2
    for _ in range(700):
        # random point on the box surface
        x, y, z = [random.uniform(-s, s) for _ in range(3)]
        axis = random.randint(0, 2)
        side = random.choice((-s, s))
        if axis == 0: x = side
        elif axis == 1: y = side
        else: z = side
        col = ribbon if abs(x) < s * 0.15 or abs(z) < s * 0.15 else colour
        pts.append((cx + x, y + s, cz + z, col))
    return pts


def make_presents():
    gold = (240, 210, 70)
    pts = []
    pts += make_box(0.85, 0.25, 0.28, (210, 40, 40), gold)
    pts += make_box(0.55, 0.75, 0.22, (40, 80, 210), gold)
    pts += make_box(-0.80, 0.40, 0.25, (110, 60, 190), (240, 240, 240))
    pts += make_box(-0.35, 0.85, 0.24, (30, 150, 60), (220, 40, 40))
    pts += make_box(0.20, -0.90, 0.26, (220, 120, 40), (240, 240, 240))
    return pts


# (name, points, time in seconds when this part appears)
LAYERS = [
    ("tree", make_tree(), 0.5),
    ("base", make_base(), 1.5),
    ("presents", make_presents(), 3.0),
    ("star", make_star(), 4.5),
    ("garland", make_garland(), 5.5),
    ("ornaments", make_ornaments(), 7.0),
]

# ---------------------------------------------------------------- rendering


def render_scene(t):
    """Return a list of (col, row, char, colour) cells for time t."""
    angle = t * ROT_SPEED
    ca, sa = math.cos(angle), math.sin(angle)
    tilt = 0.25                                    # look slightly down on it
    ct, st = math.cos(tilt), math.sin(tilt)
    scale = HEIGHT * 0.30                          # pixels per world unit
    zbuf = {}

    for name, pts, start in LAYERS:
        if t < start:
            continue
        grow = min(1.0, (t - start) / 1.2)         # fade/grow in over 1.2 s
        for x, y, z, col in pts:
            if name == "tree" and y > grow * 1.6:  # tree grows from the bottom up
                continue
            if name != "tree" and random.random() > grow:
                continue
            # rotate around vertical axis
            rx = x * ca - z * sa
            rz = x * sa + z * ca
            # tilt camera
            ry = (y - 0.8) * ct + rz * st
            rz2 = -(y - 0.8) * st + rz * ct
            # perspective projection to character grid
            p = 3.2 / (3.2 + rz2)
            c = int((WIDTH / 2 + rx * scale * p) / CELL_W)
            r = int((HEIGHT * 0.5 - ry * scale * p) / CELL_H)
            if 0 <= c < COLS and 0 <= r < ROWS:
                key = (c, r)
                if key not in zbuf or rz2 < zbuf[key][0]:
                    zbuf[key] = (rz2, col)

    cells = []
    for (c, r), (depth, col) in zbuf.items():
        light = max(0.3, min(1.0, 1.0 - depth * 0.5))   # nearer = brighter
        ch = CHARS[int(light * (len(CHARS) - 1))]
        shade = tuple(int(v * light) for v in col)
        cells.append((c, r, ch, shade))
    return cells


class Snow:
    def __init__(self, n=250):
        self.flakes = [[random.uniform(0, WIDTH), random.uniform(0, HEIGHT),
                        random.uniform(20, 60)] for _ in range(n)]

    def update(self, dt):
        for f in self.flakes:
            f[1] += f[2] * dt
            f[0] += math.sin(f[1] * 0.02) * 0.3
            if f[1] > HEIGHT:
                f[0], f[1] = random.uniform(0, WIDTH), 0


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Christmas Tree")
    font = pygame.font.SysFont("consolas,couriernew,monospace", CELL_H + 1, bold=True)
    glyphs = {}                                   # cache rendered characters
    snow = Snow()
    clock = pygame.time.Clock()
    t = 0.0

    running = True
    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False

        dt = clock.tick(FPS) / 1000
        t += dt
        snow.update(dt)

        screen.fill((0, 0, 0))
        for x, y, speed in snow.flakes:
            b = int(120 + speed * 2)
            pygame.draw.circle(screen, (b, b, b), (int(x), int(y)), 1)

        for c, r, ch, col in render_scene(t):
            key = (ch, col)
            if key not in glyphs:
                glyphs[key] = font.render(ch, True, col)
            screen.blit(glyphs[key], (c * CELL_W, r * CELL_H))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
