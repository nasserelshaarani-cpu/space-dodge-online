import pygame
import random
import sys
import math
import json
import os
import asyncio

# =============================================
#  SPACE DODGE v4.0 ONLINE - Nasser @ BEMEA
#  Skins + Leaderboard + Firebase + Pygbag
# =============================================

pygame.init()

# --- SCREEN ---
WIDTH = 500
HEIGHT = 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Dodge")

# --- COLORS ---
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
CYAN = (0, 255, 255)
RED = (255, 50, 50)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
NEON_GREEN = (0, 255, 150)
PURPLE = (180, 0, 255)
PINK = (255, 100, 200)
DARK_BG = (5, 5, 20)
GRAY = (100, 100, 100)
DARK_GRAY = (60, 60, 60)
GOLD = (255, 215, 0)

# --- FONTS ---
font_tiny = pygame.font.SysFont("consolas", 16)
font_small = pygame.font.SysFont("consolas", 20)
font_med = pygame.font.SysFont("consolas", 28, bold=True)
font_big = pygame.font.SysFont("consolas", 52, bold=True)
font_title = pygame.font.SysFont("consolas", 60, bold=True)
font_input = pygame.font.SysFont("consolas", 32, bold=True)

# --- ENGINE ---
clock = pygame.time.Clock()
FPS = 60

# --- SAVE FILE ---
SAVE_FILE = "save_data.json"


def load_save():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {"high_score": 0, "unlocked_skins": ["classic"], "selected_skin": "classic", "leaderboard": []}


def save_game(data):
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(data, f)
    except Exception:
        pass


save = load_save()

# --- FIREBASE CONFIG ---
# Replace YOUR-PROJECT-ID with your actual Firebase project ID
FIREBASE_URL = "https://YOUR-PROJECT-ID.firebaseio.com"


def firebase_submit(name, sc):
    """Submit score to Firebase (works in browser via pygbag)"""
    try:
        import platform
        if hasattr(platform, "window"):
            url = FIREBASE_URL + "/scores.json"
            js = 'fetch("' + url + '", {method: "POST", body: JSON.stringify({name: "' + name + '", score: ' + str(sc) + ', timestamp: Date.now()}), headers: {"Content-Type": "application/json"}})'
            platform.window.eval(js)
    except Exception:
        pass


def firebase_fetch():
    """Fetch leaderboard from Firebase (works in browser via pygbag)"""
    try:
        import platform
        if hasattr(platform, "window"):
            url = FIREBASE_URL + "/scores.json"
            js = 'fetch("' + url + '").then(r => r.json()).then(data => { if(data){ let scores = Object.values(data); scores.sort((a,b) => b.score - a.score); window._firebase_scores = JSON.stringify(scores.slice(0, 10)); } })'
            platform.window.eval(js)
    except Exception:
        pass


# --- SKINS ---
SKINS = [
    {"id": "classic",  "name": "Classic",    "color": CYAN,       "outline": WHITE,     "unlock": 0,   "desc": "Default ship"},
    {"id": "neon",     "name": "Neon Green", "color": NEON_GREEN, "outline": WHITE,     "unlock": 20,  "desc": "Score 20 to unlock"},
    {"id": "inferno",  "name": "Inferno",    "color": RED,        "outline": ORANGE,    "unlock": 50,  "desc": "Score 50 to unlock"},
    {"id": "galaxy",   "name": "Galaxy",     "color": PURPLE,     "outline": PINK,      "unlock": 100, "desc": "Score 100 to unlock"},
    {"id": "gold",     "name": "Gold",       "color": GOLD,       "outline": YELLOW,    "unlock": 150, "desc": "Score 150 to unlock"},
    {"id": "shadow",   "name": "Shadow",     "color": (50, 50, 50), "outline": WHITE,   "unlock": 250, "desc": "Score 250 to unlock"},
]


def get_skin():
    sid = save.get("selected_skin", "classic")
    for s in SKINS:
        if s["id"] == sid:
            return s
    return SKINS[0]


def check_unlocks():
    hs = save.get("high_score", 0)
    for s in SKINS:
        if hs >= s["unlock"] and s["id"] not in save["unlocked_skins"]:
            save["unlocked_skins"].append(s["id"])
    save_game(save)


# --- GAME STATES ---
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"
STATE_SKINS = "skins"
STATE_LEADERBOARD = "leaderboard"
STATE_NAME_INPUT = "name_input"
state = STATE_MENU
menu_selection = 0

# ===================
#  STARS BACKGROUND
# ===================
stars = []
for i in range(120):
    stars.append({
        "x": random.randint(0, WIDTH),
        "y": random.randint(0, HEIGHT),
        "size": random.choice([1, 1, 1, 2, 2, 3]),
        "speed": random.uniform(0.3, 2.0),
        "brightness": random.randint(100, 255)
    })


def draw_stars():
    for s in stars:
        b = s["brightness"] + random.randint(-20, 20)
        b = max(80, min(255, b))
        pygame.draw.circle(screen, (b, b, b), (int(s["x"]), int(s["y"])), s["size"])
        s["y"] += s["speed"]
        if s["y"] > HEIGHT:
            s["y"] = 0
            s["x"] = random.randint(0, WIDTH)


# ===================
#  SPACESHIP
# ===================
ship_x = float(WIDTH // 2)
ship_y = float(HEIGHT - 100)
ship_speed = 6
SHIP_W = 40
SHIP_H = 50
ship_tilt = 0.0
lives = 3


def draw_ship(x, y, tilt, ox=0, oy=0, shielded=False, skin=None):
    if skin is None:
        skin = get_skin()
    x += ox
    y += oy
    tilt_off = tilt * 5
    ship_color = skin["color"]
    ship_outline = skin["outline"]

    # Shield bubble
    if shielded:
        pulse = int(15 + 8 * math.sin(pygame.time.get_ticks() * 0.01))
        glow = pygame.Surface((120, 120), pygame.SRCALPHA)
        pygame.draw.circle(glow, (0, 255, 255, 40), (60, 60), 55)
        pygame.draw.circle(glow, (0, 255, 255, 70), (60, 60), 45)
        screen.blit(glow, (int(x) - 60, int(y) - 55))
        pygame.draw.circle(screen, CYAN, (int(x), int(y)), 42, 2)

    # Glow under ship
    glow = pygame.Surface((80, 80), pygame.SRCALPHA)
    gc = ship_color
    pygame.draw.circle(glow, (gc[0], gc[1], gc[2], 25), (40, 40), 40)
    screen.blit(glow, (int(x) - 40, int(y) - 20))

    # Body
    nose = (x + tilt_off, y - SHIP_H // 2)
    left = (x - SHIP_W // 2, y + SHIP_H // 2)
    right = (x + SHIP_W // 2, y + SHIP_H // 2)
    pygame.draw.polygon(screen, ship_color, [nose, left, right])
    pygame.draw.polygon(screen, ship_outline, [nose, left, right], 1)

    # Cockpit
    pygame.draw.circle(screen, (200, 230, 255), (int(x), int(y) - 2), 7)
    pygame.draw.circle(screen, (50, 80, 120), (int(x), int(y) - 2), 5)

    # Left wing
    wc = (max(0, ship_color[0] - 40), max(0, ship_color[1] - 40), max(0, ship_color[2] - 40))
    pygame.draw.polygon(screen, wc, [
        (x - SHIP_W // 2, y + SHIP_H // 2),
        (x - SHIP_W // 2 - 18, y + SHIP_H // 2 + 12),
        (x - SHIP_W // 4, y + SHIP_H // 4)
    ])
    # Right wing
    pygame.draw.polygon(screen, wc, [
        (x + SHIP_W // 2, y + SHIP_H // 2),
        (x + SHIP_W // 2 + 18, y + SHIP_H // 2 + 12),
        (x + SHIP_W // 4, y + SHIP_H // 4)
    ])

    # Wing tip lights
    pygame.draw.circle(screen, RED, (int(x - SHIP_W // 2 - 13), int(y + SHIP_H // 2 + 8)), 2)
    pygame.draw.circle(screen, NEON_GREEN, (int(x + SHIP_W // 2 + 13), int(y + SHIP_H // 2 + 8)), 2)

    # Engine flames
    fh = random.randint(12, 30)
    for fx in [-6, 6]:
        pygame.draw.polygon(screen, ORANGE, [
            (x + fx - 5, y + SHIP_H // 2),
            (x + fx + 5, y + SHIP_H // 2),
            (x + fx, y + SHIP_H // 2 + fh)
        ])
        pygame.draw.polygon(screen, YELLOW, [
            (x + fx - 3, y + SHIP_H // 2),
            (x + fx + 3, y + SHIP_H // 2),
            (x + fx, y + SHIP_H // 2 + fh - 5)
        ])


# ===================
#  ASTEROIDS
# ===================
asteroids = []
ast_base_speed = 3.0
spawn_timer = 0
spawn_rate = 40


def spawn_asteroid():
    size = random.randint(15, 45)
    bumps = []
    for angle in range(0, 360, 30):
        r = size + random.randint(-10, 10)
        bumps.append((r * math.cos(math.radians(angle)),
                       r * math.sin(math.radians(angle))))
    return {
        "x": float(random.randint(size + 10, WIDTH - size - 10)),
        "y": float(-size - 20),
        "size": size,
        "speed": random.uniform(2, ast_base_speed + 1.5),
        "bumps": bumps,
        "rot": random.uniform(0, 360),
        "rot_spd": random.uniform(-2, 2),
        "color": random.choice([
            (160, 160, 160), (140, 120, 100),
            (180, 170, 150), (120, 110, 105)
        ])
    }


def draw_asteroid(a, ox=0, oy=0):
    pts = []
    for bx, by in a["bumps"]:
        ang = math.radians(a["rot"])
        rx = bx * math.cos(ang) - by * math.sin(ang)
        ry = bx * math.sin(ang) + by * math.cos(ang)
        pts.append((a["x"] + rx + ox, a["y"] + ry + oy))

    pygame.draw.polygon(screen, (20, 20, 20), [(p[0] + 3, p[1] + 3) for p in pts])
    pygame.draw.polygon(screen, a["color"], pts)
    pygame.draw.polygon(screen, (80, 80, 80), pts, 2)
    c = a["color"]
    dark = (max(0, c[0] - 30), max(0, c[1] - 30), max(0, c[2] - 30))
    pygame.draw.circle(screen, dark,
                       (int(a["x"] - a["size"] // 4 + ox), int(a["y"] + oy)),
                       max(1, a["size"] // 5))
    pygame.draw.circle(screen, dark,
                       (int(a["x"] + a["size"] // 3 + ox), int(a["y"] + a["size"] // 4 + oy)),
                       max(1, a["size"] // 6))


def hit_check(sx, sy, a):
    return math.sqrt((sx - a["x"]) ** 2 + (sy - a["y"]) ** 2) < (a["size"] + 12)


# ===================
#  BULLETS
# ===================
bullets = []
BULLET_SPEED = 10
can_shoot = False
gun_timer = 0
GUN_DURATION = 5 * 60


def shoot(x, y):
    bullets.append({"x": float(x), "y": float(y - SHIP_H // 2)})


def draw_bullet(b, ox=0, oy=0):
    glow = pygame.Surface((20, 30), pygame.SRCALPHA)
    pygame.draw.ellipse(glow, (255, 50, 50, 60), (0, 0, 20, 30))
    screen.blit(glow, (int(b["x"]) - 10 + ox, int(b["y"]) - 15 + oy))
    pygame.draw.ellipse(screen, RED, (int(b["x"]) - 3 + ox, int(b["y"]) - 8 + oy, 6, 16))
    pygame.draw.ellipse(screen, ORANGE, (int(b["x"]) - 2 + ox, int(b["y"]) - 6 + oy, 4, 10))


# ===================
#  POWER-UPS
# ===================
powerups = []
powerup_timer = 0
POWERUP_INTERVAL = 8 * 60

shield_active = False
shield_timer = 0
SHIELD_DURATION = 5 * 60

slow_active = False
slow_timer = 0
SLOW_DURATION = 4 * 60

notif_text = ""
notif_timer = 0
notif_color = WHITE

POWERUP_TYPES = [
    {"type": "shield", "label": "SHIELD", "color": CYAN, "icon": "S"},
    {"type": "gun", "label": "LASER", "color": RED, "icon": "G"},
    {"type": "slow", "label": "SLOW-MO", "color": PURPLE, "icon": "~"},
    {"type": "life", "label": "+1 LIFE", "color": NEON_GREEN, "icon": "+"},
    {"type": "nuke", "label": "NUKE!", "color": YELLOW, "icon": "!"},
]


def spawn_powerup():
    pw = random.choice(POWERUP_TYPES)
    return {
        "x": float(random.randint(30, WIDTH - 30)),
        "y": float(-20),
        "type": pw["type"],
        "label": pw["label"],
        "color": pw["color"],
        "icon": pw["icon"],
        "bob": random.uniform(0, 6.28)
    }


def draw_powerup(p, ox=0, oy=0):
    x = p["x"] + ox
    y = p["y"] + oy
    bob = math.sin(p["bob"]) * 5
    y += bob

    glow = pygame.Surface((60, 60), pygame.SRCALPHA)
    alpha = int(60 + 30 * math.sin(p["bob"] * 2))
    pc = p["color"]
    pygame.draw.circle(glow, (pc[0], pc[1], pc[2], alpha), (30, 30), 28)
    screen.blit(glow, (int(x) - 30, int(y) - 30))

    sz = 18
    pts = [
        (x, y - sz),
        (x + sz, y),
        (x, y + sz),
        (x - sz, y),
    ]
    pygame.draw.polygon(screen, p["color"], pts)
    pygame.draw.polygon(screen, WHITE, pts, 2)

    ic = font_med.render(p["icon"], True, BLACK)
    screen.blit(ic, (int(x) - ic.get_width() // 2, int(y) - ic.get_height() // 2))

    lbl = font_tiny.render(p["label"], True, p["color"])
    screen.blit(lbl, (int(x) - lbl.get_width() // 2, int(y) + sz + 5))


def show_notif(text, color):
    global notif_text, notif_timer, notif_color
    notif_text = text
    notif_timer = 90
    notif_color = color


def draw_notif(ox=0, oy=0):
    global notif_timer
    if notif_timer > 0:
        notif_timer -= 1
        alpha = min(255, notif_timer * 5)
        y = 100 + (90 - notif_timer) * 0.3
        txt = font_med.render(notif_text, True, notif_color)
        glow = pygame.Surface((txt.get_width() + 40, txt.get_height() + 20), pygame.SRCALPHA)
        glow.fill((0, 0, 0, min(120, alpha)))
        screen.blit(glow, (WIDTH // 2 - glow.get_width() // 2 + ox, int(y) - 10 + oy))
        screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2 + ox, int(y) + oy))


# ===================
#  PARTICLES
# ===================
particles = []


def boom(x, y):
    for i in range(40):
        ang = random.uniform(0, 2 * math.pi)
        spd = random.uniform(1, 9)
        particles.append({
            "x": x, "y": y,
            "dx": math.cos(ang) * spd, "dy": math.sin(ang) * spd,
            "life": random.randint(25, 55), "max": 55,
            "color": random.choice([RED, ORANGE, YELLOW, WHITE, CYAN])
        })


def small_boom(x, y, color):
    for i in range(15):
        ang = random.uniform(0, 2 * math.pi)
        spd = random.uniform(1, 5)
        particles.append({
            "x": x, "y": y,
            "dx": math.cos(ang) * spd, "dy": math.sin(ang) * spd,
            "life": random.randint(15, 30), "max": 30,
            "color": random.choice([color, WHITE, YELLOW])
        })


def nuke_boom():
    for i in range(80):
        ang = random.uniform(0, 2 * math.pi)
        spd = random.uniform(2, 12)
        particles.append({
            "x": float(WIDTH // 2), "y": float(HEIGHT // 2),
            "dx": math.cos(ang) * spd, "dy": math.sin(ang) * spd,
            "life": random.randint(30, 60), "max": 60,
            "color": random.choice([YELLOW, ORANGE, WHITE, RED])
        })


def trail(x, y):
    for i in range(2):
        particles.append({
            "x": x + random.uniform(-5, 5), "y": y + SHIP_H // 2,
            "dx": random.uniform(-0.5, 0.5), "dy": random.uniform(1, 3),
            "life": random.randint(10, 20), "max": 20,
            "color": random.choice([ORANGE, YELLOW, (255, 200, 50)])
        })


def update_particles():
    for p in particles[:]:
        p["x"] += p["dx"]
        p["y"] += p["dy"]
        p["dx"] *= 0.97
        p["dy"] *= 0.97
        p["life"] -= 1
        if p["life"] > 0:
            size = max(1, int(4 * (p["life"] / p["max"])))
            pygame.draw.circle(screen, p["color"], (int(p["x"]), int(p["y"])), size)
        else:
            particles.remove(p)


# ===================
#  SCREEN SHAKE
# ===================
shake = 0
sh_x = 0
sh_y = 0


def update_shake():
    global shake, sh_x, sh_y
    if shake > 0:
        sh_x = random.randint(-int(shake), int(shake))
        sh_y = random.randint(-int(shake), int(shake))
        shake *= 0.85
        if shake < 0.5:
            shake = sh_x = sh_y = 0


# ===================
#  HUD
# ===================
score = 0
high_score = save.get("high_score", 0)
game_time = 0


def draw_hud():
    bar = pygame.Surface((WIDTH, 55), pygame.SRCALPHA)
    bar.fill((0, 0, 0, 130))
    screen.blit(bar, (0, 0))

    screen.blit(font_small.render("SCORE  " + str(score), True, WHITE), (15, 5))

    hs = font_tiny.render("BEST: " + str(high_score), True, YELLOW)
    screen.blit(hs, (WIDTH // 2 - hs.get_width() // 2, 7))

    lvl = min(10, 1 + score // 10)
    screen.blit(font_tiny.render("LVL " + str(lvl), True, NEON_GREEN), (WIDTH - 70, 4))

    bx, by, bw, bh = WIDTH - 100, 24, 80, 6
    pygame.draw.rect(screen, (40, 40, 40), (bx, by, bw, bh), border_radius=3)
    fill = min(bw, bw * (lvl / 10))
    color = NEON_GREEN if lvl < 5 else ORANGE if lvl < 8 else RED
    pygame.draw.rect(screen, color, (bx, by, fill, bh), border_radius=3)

    for i in range(lives):
        hx = 15 + i * 25
        hy = 32
        pygame.draw.polygon(screen, RED, [
            (hx, hy + 4), (hx + 5, hy), (hx + 10, hy + 4),
            (hx + 5, hy + 10)
        ])

    active_effects = []
    if shield_active:
        pct = shield_timer / SHIELD_DURATION
        active_effects.append(("SHIELD", CYAN, pct))
    if can_shoot:
        pct = gun_timer / GUN_DURATION
        active_effects.append(("LASER", RED, pct))
    if slow_active:
        pct = slow_timer / SLOW_DURATION
        active_effects.append(("SLOW-MO", PURPLE, pct))

    if active_effects:
        by2 = HEIGHT - 40
        total_w = len(active_effects) * 130
        start_x = WIDTH // 2 - total_w // 2

        bg = pygame.Surface((total_w + 20, 35), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 120))
        screen.blit(bg, (start_x - 10, by2 - 5))

        for i, (name, col, pct) in enumerate(active_effects):
            ex = start_x + i * 130
            screen.blit(font_tiny.render(name, True, col), (ex, by2 - 2))
            pygame.draw.rect(screen, (40, 40, 40), (ex, by2 + 16, 100, 6), border_radius=3)
            pygame.draw.rect(screen, col, (ex, by2 + 16, int(100 * pct), 6), border_radius=3)


# ===================
#  NAME INPUT
# ===================
player_name = ""
name_cursor_blink = 0


def draw_name_input():
    global name_cursor_blink
    name_cursor_blink += 1

    dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dark.fill((0, 0, 0, 180))
    screen.blit(dark, (0, 0))

    t = font_big.render("GAME OVER", True, RED)
    screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 100))

    s = font_med.render("Score: " + str(score), True, WHITE)
    screen.blit(s, (WIDTH // 2 - s.get_width() // 2, 180))

    if score >= high_score and score > 0:
        nb = font_small.render("* NEW BEST! *", True, YELLOW)
        screen.blit(nb, (WIDTH // 2 - nb.get_width() // 2, 220))

    p = font_small.render("Enter your name:", True, CYAN)
    screen.blit(p, (WIDTH // 2 - p.get_width() // 2, 290))

    bx2, by2, bw2, bh2 = WIDTH // 2 - 130, 330, 260, 50
    pygame.draw.rect(screen, (20, 20, 40), (bx2, by2, bw2, bh2), border_radius=8)
    pygame.draw.rect(screen, CYAN, (bx2, by2, bw2, bh2), 2, border_radius=8)

    display_name = player_name
    if name_cursor_blink % 60 < 35:
        display_name += "_"
    nt = font_input.render(display_name, True, WHITE)
    screen.blit(nt, (bx2 + 15, by2 + 10))

    h1 = font_tiny.render("Type your name, then press ENTER", True, (150, 150, 170))
    screen.blit(h1, (WIDTH // 2 - h1.get_width() // 2, 400))

    h2 = font_tiny.render("Max 10 characters", True, (100, 100, 120))
    screen.blit(h2, (WIDTH // 2 - h2.get_width() // 2, 425))

    # Skin unlock notification
    newly_unlocked = []
    for sk in SKINS:
        if score >= sk["unlock"] and sk["id"] not in save.get("unlocked_skins", ["classic"]):
            newly_unlocked.append(sk["name"])
    if newly_unlocked:
        uy = 470
        ut = font_small.render("SKINS UNLOCKED!", True, GOLD)
        screen.blit(ut, (WIDTH // 2 - ut.get_width() // 2, uy))
        for idx, sn in enumerate(newly_unlocked):
            st = font_tiny.render("+ " + sn, True, NEON_GREEN)
            screen.blit(st, (WIDTH // 2 - st.get_width() // 2, uy + 28 + idx * 20))


# ===================
#  LEADERBOARD SCREEN
# ===================
def draw_leaderboard():
    dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dark.fill((0, 0, 0, 200))
    screen.blit(dark, (0, 0))

    t = font_big.render("LEADERBOARD", True, GOLD)
    screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 40))

    pygame.draw.line(screen, GOLD, (50, 100), (WIDTH - 50, 100), 2)

    screen.blit(font_small.render("RANK", True, CYAN), (40, 115))
    screen.blit(font_small.render("NAME", True, CYAN), (120, 115))
    screen.blit(font_small.render("SCORE", True, CYAN), (370, 115))

    pygame.draw.line(screen, (60, 60, 80), (40, 142), (WIDTH - 40, 142), 1)

    lb = save.get("leaderboard", [])
    lb_sorted = sorted(lb, key=lambda x: x.get("score", 0), reverse=True)[:10]

    if len(lb_sorted) == 0:
        nt2 = font_small.render("No scores yet!", True, GRAY)
        screen.blit(nt2, (WIDTH // 2 - nt2.get_width() // 2, 250))
    else:
        for i, entry in enumerate(lb_sorted):
            y = 150 + i * 45
            rank = i + 1

            if rank <= 3:
                row_bg = pygame.Surface((WIDTH - 60, 40), pygame.SRCALPHA)
                if rank == 1:
                    row_bg.fill((255, 215, 0, 30))
                elif rank == 2:
                    row_bg.fill((192, 192, 192, 25))
                else:
                    row_bg.fill((205, 127, 50, 20))
                screen.blit(row_bg, (30, y))

            if rank == 1:
                rc = GOLD
            elif rank == 2:
                rc = (192, 192, 192)
            elif rank == 3:
                rc = (205, 127, 50)
            else:
                rc = WHITE

            rt = font_small.render("#" + str(rank), True, rc)
            screen.blit(rt, (50, y + 8))

            name = entry.get("name", "???")[:10]
            screen.blit(font_small.render(name, True, WHITE), (120, y + 8))

            sc2 = entry.get("score", 0)
            screen.blit(font_small.render(str(sc2), True, YELLOW), (380, y + 8))

    h = font_tiny.render("Press ESC to go back", True, (100, 100, 120))
    screen.blit(h, (WIDTH // 2 - h.get_width() // 2, HEIGHT - 40))


# ===================
#  SKINS SCREEN
# ===================
skin_selection = 0
skin_anim_t = 0


def draw_skins_screen():
    global skin_anim_t
    skin_anim_t += 1

    dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dark.fill((0, 0, 0, 210))
    screen.blit(dark, (0, 0))

    t = font_big.render("SKINS", True, CYAN)
    screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 30))

    sub = font_tiny.render("UP/DOWN to browse, ENTER to equip, ESC back", True, (120, 120, 140))
    screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 85))

    for i, sk in enumerate(SKINS):
        y = 120 + i * 85
        unlocked = sk["id"] in save.get("unlocked_skins", ["classic"])
        selected = (i == skin_selection)
        equipped = (sk["id"] == save.get("selected_skin", "classic"))

        bx3, by3, bw3, bh3 = 40, y, WIDTH - 80, 75
        if selected:
            glow_s = pygame.Surface((bw3 + 10, bh3 + 10), pygame.SRCALPHA)
            ga = int(30 + 15 * math.sin(skin_anim_t * 0.08))
            pygame.draw.rect(glow_s, (0, 255, 255, ga), (0, 0, bw3 + 10, bh3 + 10), border_radius=12)
            screen.blit(glow_s, (bx3 - 5, by3 - 5))

        bg_color = (20, 25, 45) if unlocked else (15, 15, 25)
        pygame.draw.rect(screen, bg_color, (bx3, by3, bw3, bh3), border_radius=10)

        border_col = CYAN if selected else (50, 50, 70)
        pygame.draw.rect(screen, border_col, (bx3, by3, bw3, bh3), 2, border_radius=10)

        if unlocked:
            draw_ship(bx3 + 45, by3 + bh3 // 2, math.sin(skin_anim_t * 0.03) * 0.2, skin=sk)
        else:
            pygame.draw.circle(screen, (60, 60, 60), (bx3 + 45, by3 + bh3 // 2), 20)
            lock = font_med.render("?", True, (100, 100, 100))
            screen.blit(lock, (bx3 + 45 - lock.get_width() // 2, by3 + bh3 // 2 - lock.get_height() // 2))

        nc = WHITE if unlocked else GRAY
        screen.blit(font_med.render(sk["name"], True, nc), (bx3 + 90, by3 + 10))

        if equipped and unlocked:
            screen.blit(font_tiny.render("EQUIPPED", True, NEON_GREEN), (bx3 + 90, by3 + 45))
        elif unlocked:
            screen.blit(font_tiny.render("UNLOCKED", True, CYAN), (bx3 + 90, by3 + 45))
        else:
            screen.blit(font_tiny.render("LOCKED - " + sk["desc"], True, (120, 80, 80)), (bx3 + 90, by3 + 45))

        if not unlocked:
            req = font_small.render(str(sk["unlock"]), True, YELLOW)
            screen.blit(req, (bx3 + bw3 - 50, by3 + 25))


# ===================
#  MAIN MENU
# ===================
menu_t = 0
MENU_OPTIONS = ["START GAME", "SKINS", "LEADERBOARD", "QUIT"]


def draw_menu():
    global menu_t
    menu_t += 1

    ty = 100 + math.sin(menu_t * 0.03) * 8

    glow = pygame.Surface((400, 80), pygame.SRCALPHA)
    ga = int(80 + 40 * math.sin(menu_t * 0.05))
    pygame.draw.ellipse(glow, (0, 255, 255, ga), (0, 0, 400, 80))
    screen.blit(glow, (WIDTH // 2 - 200, int(ty) - 15))

    t1 = font_title.render("SPACE", True, WHITE)
    screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, int(ty)))
    t2 = font_title.render("DODGE", True, CYAN)
    screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, int(ty) + 60))

    sub = font_tiny.render("Navigate through the asteroid field!", True, (150, 150, 180))
    screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, int(ty) + 125))

    for i, opt in enumerate(MENU_OPTIONS):
        y = 320 + i * 55
        if i == menu_selection:
            bw4, bh4 = 280, 42
            bx4 = WIDTH // 2 - bw4 // 2
            g = pygame.Surface((bw4 + 20, bh4 + 20), pygame.SRCALPHA)
            a = int(40 + 20 * math.sin(menu_t * 0.08))
            pygame.draw.rect(g, (0, 255, 255, a), (0, 0, bw4 + 20, bh4 + 20), border_radius=10)
            screen.blit(g, (bx4 - 10, y - 10))
            pygame.draw.rect(screen, (0, 60, 80), (bx4, y, bw4, bh4), border_radius=8)
            pygame.draw.rect(screen, CYAN, (bx4, y, bw4, bh4), 2, border_radius=8)
            screen.blit(font_small.render(">", True, CYAN), (bx4 + 15, y + 10))
            txt = font_med.render(opt, True, WHITE)
            screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2 + 10, y + 6))
        else:
            txt = font_med.render(opt, True, (100, 100, 120))
            screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, y + 6))

    # Ship preview
    sy = 560 + math.sin(menu_t * 0.04) * 15
    draw_ship(WIDTH // 2, sy, math.sin(menu_t * 0.02) * 0.3)

    cs = get_skin()
    sn = font_tiny.render("Skin: " + cs["name"], True, cs["color"])
    screen.blit(sn, (WIDTH // 2 - sn.get_width() // 2, 620))

    h = font_tiny.render("Arrows: Move | SPACE: Shoot | ENTER: Select", True, (80, 80, 100))
    screen.blit(h, (WIDTH // 2 - h.get_width() // 2, HEIGHT - 40))

    cr = font_tiny.render("v4.0 ONLINE - by Nasser @ BEMEA", True, (50, 50, 70))
    screen.blit(cr, (WIDTH // 2 - cr.get_width() // 2, HEIGHT - 20))


# ===================
#  GAME OVER
# ===================
go_timer = 0


def draw_game_over():
    global go_timer
    go_timer += 1

    dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dark.fill((0, 0, 0, min(150, go_timer * 3)))
    screen.blit(dark, (0, 0))

    for a in asteroids:
        draw_asteroid(a)

    update_particles()

    if go_timer > 30:
        gy = 200 + math.sin(go_timer * 0.04) * 5
        glow = pygame.Surface((350, 70), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 0, 0, 50), (0, 0, 350, 70))
        screen.blit(glow, (WIDTH // 2 - 175, int(gy) - 10))

        go = font_big.render("GAME OVER", True, RED)
        screen.blit(go, (WIDTH // 2 - go.get_width() // 2, int(gy)))

        bx5 = WIDTH // 2 - 110
        by5 = 310
        bw5 = 220
        bh5 = 110
        pygame.draw.rect(screen, (10, 10, 30), (bx5, by5, bw5, bh5), border_radius=10)
        pygame.draw.rect(screen, (60, 60, 80), (bx5, by5, bw5, bh5), 1, border_radius=10)

        sl = font_tiny.render("SCORE", True, (150, 150, 170))
        screen.blit(sl, (WIDTH // 2 - sl.get_width() // 2, by5 + 10))
        sv = font_big.render(str(score), True, WHITE)
        screen.blit(sv, (WIDTH // 2 - sv.get_width() // 2, by5 + 28))

        if score >= high_score and score > 0:
            ht = font_small.render("* NEW BEST! *", True, YELLOW)
        else:
            ht = font_small.render("Best: " + str(high_score), True, YELLOW)
        screen.blit(ht, (WIDTH // 2 - ht.get_width() // 2, by5 + 80))

        if go_timer > 60:
            if go_timer % 60 < 40:
                r = font_small.render("Press ENTER to save score", True, CYAN)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, 460))

            m = font_tiny.render("Press ESC for menu (skip save)", True, (80, 80, 100))
            screen.blit(m, (WIDTH // 2 - m.get_width() // 2, 500))


# ===================
#  RESET
# ===================
def reset_game():
    global ship_x, ship_y, ship_tilt
    global asteroids, particles, bullets, powerups
    global score, game_time, lives
    global ast_base_speed, spawn_rate, spawn_timer
    global shake, go_timer, powerup_timer
    global shield_active, shield_timer
    global can_shoot, gun_timer
    global slow_active, slow_timer
    global notif_timer, player_name
    ship_x = float(WIDTH // 2)
    ship_y = float(HEIGHT - 100)
    ship_tilt = 0.0
    asteroids = []
    particles = []
    bullets = []
    powerups = []
    score = game_time = 0
    lives = 3
    ast_base_speed = 3.0
    spawn_rate = 40
    spawn_timer = 0
    shake = 0
    go_timer = 0
    powerup_timer = 0
    shield_active = False
    shield_timer = 0
    can_shoot = False
    gun_timer = 0
    slow_active = False
    slow_timer = 0
    notif_timer = 0
    player_name = ""


def submit_score():
    global high_score
    if score > high_score:
        high_score = score
        save["high_score"] = high_score
    check_unlocks()
    name = player_name.strip() if player_name.strip() else "Anonymous"
    lb = save.get("leaderboard", [])
    lb.append({"name": name, "score": score})
    lb = sorted(lb, key=lambda x: x.get("score", 0), reverse=True)[:50]
    save["leaderboard"] = lb
    save_game(save)
    firebase_submit(name, score)


# =============================
#       MAIN GAME LOOP
# =============================
shoot_cooldown = 0


async def main():
    global state, menu_selection, score, high_score, lives
    global ship_x, ship_y, ship_tilt, game_time
    global asteroids, particles, bullets, powerups
    global ast_base_speed, spawn_rate, spawn_timer
    global shake, sh_x, sh_y, go_timer, powerup_timer
    global shield_active, shield_timer
    global can_shoot, gun_timer
    global slow_active, slow_timer
    global shoot_cooldown, player_name
    global skin_selection

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                # --- MENU ---
                if state == STATE_MENU:
                    if event.key == pygame.K_UP:
                        menu_selection = (menu_selection - 1) % len(MENU_OPTIONS)
                    elif event.key == pygame.K_DOWN:
                        menu_selection = (menu_selection + 1) % len(MENU_OPTIONS)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if menu_selection == 0:
                            reset_game()
                            state = STATE_PLAYING
                        elif menu_selection == 1:
                            skin_selection = 0
                            state = STATE_SKINS
                        elif menu_selection == 2:
                            state = STATE_LEADERBOARD
                            firebase_fetch()
                        elif menu_selection == 3:
                            pygame.quit()
                            sys.exit()

                # --- GAME OVER ---
                elif state == STATE_GAME_OVER:
                    if event.key == pygame.K_RETURN and go_timer > 60:
                        player_name = ""
                        state = STATE_NAME_INPUT
                    elif event.key == pygame.K_ESCAPE:
                        if score > high_score:
                            high_score = score
                            save["high_score"] = high_score
                            check_unlocks()
                            save_game(save)
                        state = STATE_MENU

                # --- NAME INPUT ---
                elif state == STATE_NAME_INPUT:
                    if event.key == pygame.K_RETURN:
                        submit_score()
                        state = STATE_MENU
                    elif event.key == pygame.K_BACKSPACE:
                        player_name = player_name[:-1]
                    elif event.key == pygame.K_ESCAPE:
                        if score > high_score:
                            high_score = score
                            save["high_score"] = high_score
                            check_unlocks()
                            save_game(save)
                        state = STATE_MENU
                    else:
                        if len(player_name) < 10 and event.unicode.isprintable() and event.unicode != "":
                            player_name += event.unicode

                # --- SKINS ---
                elif state == STATE_SKINS:
                    if event.key == pygame.K_UP:
                        skin_selection = (skin_selection - 1) % len(SKINS)
                    elif event.key == pygame.K_DOWN:
                        skin_selection = (skin_selection + 1) % len(SKINS)
                    elif event.key == pygame.K_RETURN:
                        sk = SKINS[skin_selection]
                        if sk["id"] in save.get("unlocked_skins", ["classic"]):
                            save["selected_skin"] = sk["id"]
                            save_game(save)
                    elif event.key == pygame.K_ESCAPE:
                        state = STATE_MENU

                # --- LEADERBOARD ---
                elif state == STATE_LEADERBOARD:
                    if event.key == pygame.K_ESCAPE:
                        state = STATE_MENU

        # --- BACKGROUND ---
        screen.fill(DARK_BG)
        draw_stars()

        # ====================
        #  MENU
        # ====================
        if state == STATE_MENU:
            draw_menu()

        # ====================
        #  PLAYING
        # ====================
        elif state == STATE_PLAYING:
            game_time += 1

            keys = pygame.key.get_pressed()
            dx = 0
            dy = 0
            if keys[pygame.K_LEFT]:
                dx = -ship_speed
            if keys[pygame.K_RIGHT]:
                dx = ship_speed
            if keys[pygame.K_UP]:
                dy = -ship_speed
            if keys[pygame.K_DOWN]:
                dy = ship_speed

            if dx != 0 and dy != 0:
                dx *= 0.707
                dy *= 0.707

            ship_x += dx
            ship_y += dy
            ship_x = max(SHIP_W // 2 + 15, min(WIDTH - SHIP_W // 2 - 15, ship_x))
            ship_y = max(SHIP_H, min(HEIGHT - SHIP_H, ship_y))

            target_tilt = dx / ship_speed if ship_speed != 0 else 0
            ship_tilt += (target_tilt - ship_tilt) * 0.2

            # Shooting
            if can_shoot and keys[pygame.K_SPACE] and shoot_cooldown <= 0:
                shoot(ship_x, ship_y)
                shoot_cooldown = 10
            if shoot_cooldown > 0:
                shoot_cooldown -= 1

            for b in bullets[:]:
                b["y"] -= BULLET_SPEED
                if b["y"] < -20:
                    bullets.remove(b)

            if game_time % 2 == 0:
                trail(ship_x, ship_y)

            # Power-up timers
            if shield_active:
                shield_timer -= 1
                if shield_timer <= 0:
                    shield_active = False

            if can_shoot:
                gun_timer -= 1
                if gun_timer <= 0:
                    can_shoot = False

            if slow_active:
                slow_timer -= 1
                if slow_timer <= 0:
                    slow_active = False

            # Spawn power-ups
            powerup_timer += 1
            if powerup_timer >= POWERUP_INTERVAL:
                powerups.append(spawn_powerup())
                powerup_timer = 0

            for p in powerups[:]:
                p["y"] += 1.5
                p["bob"] += 0.08

                dist = math.sqrt((ship_x - p["x"]) ** 2 + (ship_y - p["y"]) ** 2)
                if dist < 35:
                    if p["type"] == "shield":
                        shield_active = True
                        shield_timer = SHIELD_DURATION
                        show_notif("SHIELD ACTIVATED!", CYAN)
                    elif p["type"] == "gun":
                        can_shoot = True
                        gun_timer = GUN_DURATION
                        show_notif("LASER ONLINE!", RED)
                    elif p["type"] == "slow":
                        slow_active = True
                        slow_timer = SLOW_DURATION
                        show_notif("SLOW-MO ENGAGED!", PURPLE)
                    elif p["type"] == "life":
                        lives = min(lives + 1, 5)
                        show_notif("+1 LIFE!", NEON_GREEN)
                    elif p["type"] == "nuke":
                        nuke_boom()
                        for a2 in asteroids:
                            small_boom(a2["x"], a2["y"], YELLOW)
                            score += 1
                        asteroids.clear()
                        shake = 20
                        show_notif("** NUKE DETONATED! **", YELLOW)

                    small_boom(p["x"], p["y"], p["color"])
                    powerups.remove(p)
                    continue

                if p["y"] > HEIGHT + 30:
                    powerups.remove(p)

            # Spawn asteroids
            spawn_timer += 1
            if spawn_timer >= spawn_rate:
                asteroids.append(spawn_asteroid())
                spawn_timer = 0

            # Update asteroids
            speed_mult = 0.4 if slow_active else 1.0

            for a in asteroids[:]:
                a["y"] += a["speed"] * speed_mult
                a["rot"] += a["rot_spd"] * speed_mult

                bullet_hit = False
                for b in bullets[:]:
                    bd = math.sqrt((b["x"] - a["x"]) ** 2 + (b["y"] - a["y"]) ** 2)
                    if bd < a["size"] + 5:
                        small_boom(a["x"], a["y"], ORANGE)
                        asteroids.remove(a)
                        bullets.remove(b)
                        score += 2
                        bullet_hit = True
                        break
                if bullet_hit:
                    continue

                if hit_check(ship_x, ship_y, a):
                    if shield_active:
                        small_boom(a["x"], a["y"], CYAN)
                        asteroids.remove(a)
                        score += 1
                    else:
                        boom(ship_x, ship_y)
                        shake = 15
                        lives -= 1
                        asteroids.remove(a)
                        if lives <= 0:
                            if score > high_score:
                                high_score = score
                            state = STATE_GAME_OVER
                            go_timer = 0
                        else:
                            show_notif("HULL DAMAGED! " + str(lives) + " lives left", RED)
                            shield_active = True
                            shield_timer = 90
                        break

                if a["y"] > HEIGHT + 60:
                    asteroids.remove(a)
                    score += 1

            ast_base_speed = 3 + (score // 10) * 0.5
            spawn_rate = max(12, 40 - score // 4)

            # Draw
            update_shake()

            for a in asteroids:
                draw_asteroid(a, sh_x, sh_y)
            for b in bullets:
                draw_bullet(b, sh_x, sh_y)
            for p in powerups:
                draw_powerup(p, sh_x, sh_y)

            update_particles()
            draw_ship(ship_x, ship_y, ship_tilt, sh_x, sh_y, shield_active)
            draw_hud()
            draw_notif(sh_x, sh_y)

        # ====================
        #  GAME OVER
        # ====================
        elif state == STATE_GAME_OVER:
            update_shake()
            draw_game_over()

        # ====================
        #  NAME INPUT
        # ====================
        elif state == STATE_NAME_INPUT:
            draw_name_input()

        # ====================
        #  SKINS
        # ====================
        elif state == STATE_SKINS:
            draw_skins_screen()

        # ====================
        #  LEADERBOARD
        # ====================
        elif state == STATE_LEADERBOARD:
            draw_leaderboard()

        pygame.display.flip()
        clock.tick(FPS)
        await asyncio.sleep(0)  # Required for Pygbag


asyncio.run(main())
