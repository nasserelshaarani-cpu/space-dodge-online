import pygame
import random
import sys
import math
import json
import os
import asyncio

# =============================================
#  SPACE DODGE ONLINE v5.0 - ULTIMATE EDITION
#  Skins + Leaderboard + Mobile + Browser Fix
#  by Nasser @ BEMEA
# =============================================

# ===========================================
#  DETECT PLATFORM
# ===========================================
IS_BROWSER = sys.platform == "emscripten"

# ===========================================
#  FIREBASE CONFIG
# ===========================================
FIREBASE_URL = ""

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

pygame.init()

# --- SCREEN ---
WIDTH = 500
HEIGHT = 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Dodge Online")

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
GOLD = (255, 215, 0)
ICE_BLUE = (173, 216, 255)
DARK_GREY = (80, 80, 90)

# --- FONTS ---
font_tiny = pygame.font.SysFont("consolas", 16)
font_small = pygame.font.SysFont("consolas", 20)
font_med = pygame.font.SysFont("consolas", 28, bold=True)
font_big = pygame.font.SysFont("consolas", 52, bold=True)
font_title = pygame.font.SysFont("consolas", 60, bold=True)
font_input = pygame.font.SysFont("consolas", 32)

# --- ENGINE ---
clock = pygame.time.Clock()
FPS = 60

# ===================
#  MOBILE / TOUCH
# ===================
touch_active = False  # Auto-detected when finger touches screen
joystick_center = (90, HEIGHT - 100)
joystick_radius = 60
joystick_inner_radius = 20
joystick_touch_id = None
joystick_dx = 0.0
joystick_dy = 0.0

fire_center = (WIDTH - 90, HEIGHT - 100)
fire_radius = 45
fire_pressed = False

# ===================
#  SKINS SYSTEM
# ===================
SKINS = [
    {"name": "Default",  "color": CYAN,       "unlock": 0,   "desc": "The classic ship"},
    {"name": "Neon",     "color": NEON_GREEN,  "unlock": 25,  "desc": "Glowing green energy"},
    {"name": "Hot Pink", "color": PINK,        "unlock": 50,  "desc": "Style over substance"},
    {"name": "Gold",     "color": GOLD,        "unlock": 100, "desc": "For the elite pilots"},
    {"name": "Shadow",   "color": DARK_GREY,   "unlock": 150, "desc": "Stealth mode engaged"},
    {"name": "Galaxy",   "color": PURPLE,      "unlock": 200, "desc": "Cosmic power unleashed"},
    {"name": "Diamond",  "color": ICE_BLUE,    "unlock": 300, "desc": "Legendary status"},
]

# ===================
#  IN-MEMORY DATA
# ===================
memory_leaderboard = []

# ===================
#  SAVE / LOAD
# ===================
SAVE_FILE = "space_dodge_save.json"
LEADERBOARD_FILE = "space_dodge_leaderboard.json"


def load_save():
    default = {
        "high_score": 0,
        "unlocked_skins": ["Default"],
        "selected_skin": "Default"
    }
    if IS_BROWSER:
        return default
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                data = json.load(f)
            for key in default:
                if key not in data:
                    data[key] = default[key]
            return data
        except Exception:
            return default
    return default


def save_game(data):
    if IS_BROWSER:
        return
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


def load_local_leaderboard():
    if IS_BROWSER:
        return memory_leaderboard[:]
    if os.path.exists(LEADERBOARD_FILE):
        try:
            with open(LEADERBOARD_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def save_local_leaderboard(board):
    if IS_BROWSER:
        return
    try:
        with open(LEADERBOARD_FILE, "w") as f:
            json.dump(board, f, indent=2)
    except Exception:
        pass


def add_score_local(name, score_val):
    global memory_leaderboard
    if IS_BROWSER:
        memory_leaderboard.append({"name": name, "score": score_val})
        memory_leaderboard.sort(key=lambda x: x["score"], reverse=True)
        memory_leaderboard = memory_leaderboard[:50]
        return
    board = load_local_leaderboard()
    board.append({"name": name, "score": score_val})
    board.sort(key=lambda x: x["score"], reverse=True)
    board = board[:50]
    save_local_leaderboard(board)


# ===================
#  FIREBASE
# ===================
def submit_score_online(name, score_val):
    if not FIREBASE_URL or not HAS_REQUESTS:
        return False
    try:
        url = f"{FIREBASE_URL}/leaderboard.json"
        data = {"name": name, "score": score_val}
        r = requests.post(url, json=data, timeout=5)
        return r.status_code == 200
    except Exception:
        return False


def fetch_leaderboard_online():
    if not FIREBASE_URL or not HAS_REQUESTS:
        return []
    try:
        url = f"{FIREBASE_URL}/leaderboard.json"
        r = requests.get(url, timeout=5)
        if r.status_code == 200 and r.json():
            data = r.json()
            entries = []
            for key, val in data.items():
                if isinstance(val, dict) and "name" in val and "score" in val:
                    entries.append({"name": val["name"], "score": val["score"]})
            entries.sort(key=lambda x: x["score"], reverse=True)
            return entries[:20]
    except Exception:
        pass
    return []


# ===================
#  LOAD SAVE DATA
# ===================
save_data = load_save()
high_score = save_data["high_score"]
unlocked_skins = save_data["unlocked_skins"]
selected_skin = save_data["selected_skin"]


def get_skin_color():
    for s in SKINS:
        if s["name"] == selected_skin:
            return s["color"]
    return CYAN


# --- GAME STATES ---
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"
STATE_NAME_ENTRY = "name_entry"
STATE_SKINS = "skins"
STATE_LEADERBOARD = "leaderboard"
state = STATE_MENU
menu_selection = 0

# ===================
#  STARS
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


def draw_ship(x, y, tilt, ox=0, oy=0, shielded=False, color=None):
    if color is None:
        color = get_skin_color()
    x += ox
    y += oy
    tilt_off = tilt * 5

    if shielded:
        glow_surf = pygame.Surface((120, 120), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (0, 255, 255, 40), (60, 60), 55)
        pygame.draw.circle(glow_surf, (0, 255, 255, 70), (60, 60), 45)
        screen.blit(glow_surf, (int(x) - 60, int(y) - 55))
        pygame.draw.circle(screen, CYAN, (int(x), int(y)), 42, 2)

    glow_surf = pygame.Surface((80, 80), pygame.SRCALPHA)
    pygame.draw.circle(glow_surf, (*color[:3], 25), (40, 40), 40)
    screen.blit(glow_surf, (int(x) - 40, int(y) - 20))

    nose = (x + tilt_off, y - SHIP_H // 2)
    left = (x - SHIP_W // 2, y + SHIP_H // 2)
    right = (x + SHIP_W // 2, y + SHIP_H // 2)
    pygame.draw.polygon(screen, color, [nose, left, right])
    pygame.draw.polygon(screen, WHITE, [nose, left, right], 1)

    pygame.draw.circle(screen, (200, 230, 255), (int(x), int(y) - 2), 7)
    pygame.draw.circle(screen, (50, 80, 120), (int(x), int(y) - 2), 5)

    wing_color = (max(0, color[0] - 40), max(0, color[1] - 40), max(0, color[2] - 40))

    pygame.draw.polygon(screen, wing_color, [
        (x - SHIP_W // 2, y + SHIP_H // 2),
        (x - SHIP_W // 2 - 18, y + SHIP_H // 2 + 12),
        (x - SHIP_W // 4, y + SHIP_H // 4)
    ])
    pygame.draw.polygon(screen, wing_color, [
        (x + SHIP_W // 2, y + SHIP_H // 2),
        (x + SHIP_W // 2 + 18, y + SHIP_H // 2 + 12),
        (x + SHIP_W // 4, y + SHIP_H // 4)
    ])

    pygame.draw.circle(screen, RED, (int(x - SHIP_W // 2 - 13), int(y + SHIP_H // 2 + 8)), 2)
    pygame.draw.circle(screen, NEON_GREEN, (int(x + SHIP_W // 2 + 13), int(y + SHIP_H // 2 + 8)), 2)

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
#  TOUCH CONTROLS
# ===================
def draw_touch_controls():
    if not touch_active:
        return

    # Virtual joystick (left side)
    joy_surf = pygame.Surface((joystick_radius * 2 + 20, joystick_radius * 2 + 20), pygame.SRCALPHA)
    pygame.draw.circle(joy_surf, (255, 255, 255, 30),
                       (joystick_radius + 10, joystick_radius + 10), joystick_radius)
    pygame.draw.circle(joy_surf, (255, 255, 255, 60),
                       (joystick_radius + 10, joystick_radius + 10), joystick_radius, 2)
    screen.blit(joy_surf, (joystick_center[0] - joystick_radius - 10,
                            joystick_center[1] - joystick_radius - 10))

    # Inner joystick position
    inner_x = joystick_center[0] + joystick_dx * joystick_radius * 0.7
    inner_y = joystick_center[1] + joystick_dy * joystick_radius * 0.7
    inner_surf = pygame.Surface((50, 50), pygame.SRCALPHA)
    pygame.draw.circle(inner_surf, (0, 255, 255, 120), (25, 25), joystick_inner_radius)
    screen.blit(inner_surf, (int(inner_x) - 25, int(inner_y) - 25))

    # Fire button (right side)
    fire_surf = pygame.Surface((fire_radius * 2 + 20, fire_radius * 2 + 20), pygame.SRCALPHA)
    fire_alpha = 80 if fire_pressed else 40
    fire_col = (255, 50, 50, fire_alpha)
    pygame.draw.circle(fire_surf, fire_col,
                       (fire_radius + 10, fire_radius + 10), fire_radius)
    pygame.draw.circle(fire_surf, (255, 50, 50, 100),
                       (fire_radius + 10, fire_radius + 10), fire_radius, 2)
    screen.blit(fire_surf, (fire_center[0] - fire_radius - 10,
                             fire_center[1] - fire_radius - 10))

    fire_txt = font_small.render("FIRE", True, (255, 100, 100))
    screen.blit(fire_txt, (fire_center[0] - fire_txt.get_width() // 2,
                            fire_center[1] - fire_txt.get_height() // 2))


def point_in_circle(px, py, cx, cy, r):
    return (px - cx) ** 2 + (py - cy) ** 2 <= r ** 2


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


def shoot_bullet(x, y):
    bullets.append({"x": float(x), "y": float(y - SHIP_H // 2)})


def draw_bullet(b, ox=0, oy=0):
    glow_surf = pygame.Surface((20, 30), pygame.SRCALPHA)
    pygame.draw.ellipse(glow_surf, (255, 50, 50, 60), (0, 0, 20, 30))
    screen.blit(glow_surf, (int(b["x"]) - 10 + ox, int(b["y"]) - 15 + oy))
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

    glow_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
    alpha = int(60 + 30 * math.sin(p["bob"] * 2))
    pygame.draw.circle(glow_surf, (*p["color"], alpha), (30, 30), 28)
    screen.blit(glow_surf, (int(x) - 30, int(y) - 30))

    sz = 18
    pts = [(x, y - sz), (x + sz, y), (x, y + sz), (x - sz, y)]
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
        glow_surf = pygame.Surface((txt.get_width() + 40, txt.get_height() + 20), pygame.SRCALPHA)
        glow_surf.fill((0, 0, 0, min(120, alpha)))
        screen.blit(glow_surf, (WIDTH // 2 - glow_surf.get_width() // 2 + ox, int(y) - 10 + oy))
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
game_time = 0


def draw_hud():
    bar = pygame.Surface((WIDTH, 55), pygame.SRCALPHA)
    bar.fill((0, 0, 0, 130))
    screen.blit(bar, (0, 0))

    screen.blit(font_small.render(f"SCORE  {score}", True, WHITE), (15, 5))

    hs = font_tiny.render(f"BEST: {high_score}", True, YELLOW)
    screen.blit(hs, (WIDTH // 2 - hs.get_width() // 2, 7))

    lvl = min(10, 1 + score // 10)
    screen.blit(font_tiny.render(f"LVL {lvl}", True, NEON_GREEN), (WIDTH - 70, 4))

    bx, by, bw, bh = WIDTH - 100, 24, 80, 6
    pygame.draw.rect(screen, (40, 40, 40), (bx, by, bw, bh), border_radius=3)
    fill = min(bw, bw * (lvl / 10))
    color = NEON_GREEN if lvl < 5 else ORANGE if lvl < 8 else RED
    pygame.draw.rect(screen, color, (bx, by, fill, bh), border_radius=3)

    for i in range(lives):
        hx = 15 + i * 25
        hy = 32
        pygame.draw.polygon(screen, RED, [
            (hx, hy + 4), (hx + 5, hy), (hx + 10, hy + 4), (hx + 5, hy + 10)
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
        by2 = HEIGHT - 155 if touch_active else HEIGHT - 40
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
#  MAIN MENU
# ===================
menu_t = 0
MENU_OPTIONS = ["START GAME", "SKINS", "LEADERBOARD", "QUIT"]


def draw_menu():
    global menu_t
    menu_t += 1

    ty = 100 + math.sin(menu_t * 0.03) * 8

    glow_surf = pygame.Surface((400, 80), pygame.SRCALPHA)
    ga = int(80 + 40 * math.sin(menu_t * 0.05))
    pygame.draw.ellipse(glow_surf, (0, 255, 255, ga), (0, 0, 400, 80))
    screen.blit(glow_surf, (WIDTH // 2 - 200, int(ty) - 15))

    t1 = font_title.render("SPACE", True, WHITE)
    screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, int(ty)))
    t2 = font_title.render("DODGE", True, CYAN)
    screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, int(ty) + 60))

    sub = font_tiny.render("Navigate through the asteroid field!", True, (150, 150, 180))
    screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, int(ty) + 125))

    skin_txt = font_tiny.render(f"Ship: {selected_skin}", True, get_skin_color())
    screen.blit(skin_txt, (WIDTH // 2 - skin_txt.get_width() // 2, int(ty) + 145))

    for i, opt in enumerate(MENU_OPTIONS):
        y = 330 + i * 55
        bw, bh = 260, 42
        bx = WIDTH // 2 - bw // 2
        if i == menu_selection:
            g = pygame.Surface((bw + 20, bh + 20), pygame.SRCALPHA)
            a = int(40 + 20 * math.sin(menu_t * 0.08))
            pygame.draw.rect(g, (0, 255, 255, a), (0, 0, bw + 20, bh + 20), border_radius=10)
            screen.blit(g, (bx - 10, y - 10))
            pygame.draw.rect(screen, (0, 60, 80), (bx, y, bw, bh), border_radius=8)
            pygame.draw.rect(screen, CYAN, (bx, y, bw, bh), 2, border_radius=8)
            screen.blit(font_small.render(">", True, CYAN), (bx + 12, y + 10))
            txt = font_med.render(opt, True, WHITE)
            screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2 + 10, y + 7))
        else:
            pygame.draw.rect(screen, (15, 15, 35), (bx, y, bw, bh), border_radius=8)
            pygame.draw.rect(screen, (60, 60, 80), (bx, y, bw, bh), 1, border_radius=8)
            txt = font_med.render(opt, True, (100, 100, 120))
            screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, y + 7))

    sy = 580 + math.sin(menu_t * 0.04) * 15
    draw_ship(WIDTH // 2, sy, math.sin(menu_t * 0.02) * 0.3)

    ctrl = "Tap buttons to navigate" if touch_active else "Arrows/WASD: Move | SPACE: Shoot | ENTER: Select"
    h = font_tiny.render(ctrl, True, (80, 80, 100))
    screen.blit(h, (WIDTH // 2 - h.get_width() // 2, HEIGHT - 40))

    cr = font_tiny.render("v5.0 MOBILE - by Nasser @ BEMEA", True, (50, 50, 70))
    screen.blit(cr, (WIDTH // 2 - cr.get_width() // 2, HEIGHT - 20))


def get_menu_button_at(mx, my):
    for i in range(len(MENU_OPTIONS)):
        y = 330 + i * 55
        bw, bh = 260, 42
        bx = WIDTH // 2 - bw // 2
        if bx <= mx <= bx + bw and y <= my <= y + bh:
            return i
    return -1


# ===================
#  SKIN SELECT
# ===================
skin_cursor = 0


def draw_skins_screen():
    global menu_t
    menu_t += 1

    t = font_big.render("SKINS", True, CYAN)
    screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 30))

    skin = SKINS[skin_cursor]
    unlocked = skin["name"] in unlocked_skins

    preview_y = 190
    if unlocked:
        draw_ship(WIDTH // 2, preview_y, math.sin(menu_t * 0.03) * 0.3, color=skin["color"])
    else:
        draw_ship(WIDTH // 2, preview_y, 0, color=(40, 40, 50))
        lock = font_big.render("?", True, (80, 80, 100))
        screen.blit(lock, (WIDTH // 2 - lock.get_width() // 2, preview_y - lock.get_height() // 2))

    name_color = skin["color"] if unlocked else (80, 80, 100)
    n = font_med.render(skin["name"], True, name_color)
    screen.blit(n, (WIDTH // 2 - n.get_width() // 2, 260))

    d = font_tiny.render(skin["desc"], True, (150, 150, 170))
    screen.blit(d, (WIDTH // 2 - d.get_width() // 2, 295))

    if unlocked:
        if skin["name"] == selected_skin:
            status = font_small.render("EQUIPPED", True, NEON_GREEN)
        else:
            status = font_small.render("Press ENTER / Tap to equip", True, YELLOW)
    else:
        status = font_small.render(f"LOCKED - Need {skin['unlock']} pts", True, RED)
    screen.blit(status, (WIDTH // 2 - status.get_width() // 2, 325))

    # Navigation arrows (also touch targets)
    if skin_cursor > 0:
        arr_l = font_big.render("<", True, CYAN)
        screen.blit(arr_l, (30, 170))
    if skin_cursor < len(SKINS) - 1:
        arr_r = font_big.render(">", True, CYAN)
        screen.blit(arr_r, (WIDTH - 60, 170))

    counter = font_tiny.render(f"{skin_cursor + 1} / {len(SKINS)}", True, (120, 120, 140))
    screen.blit(counter, (WIDTH // 2 - counter.get_width() // 2, 360))

    # Dots
    dot_y = 400
    total_dot_w = len(SKINS) * 35
    dot_start = WIDTH // 2 - total_dot_w // 2
    for i, s in enumerate(SKINS):
        dx = dot_start + i * 35 + 10
        col = s["color"] if s["name"] in unlocked_skins else (40, 40, 50)
        radius = 12 if i == skin_cursor else 8
        pygame.draw.circle(screen, col, (dx, dot_y), radius)
        if i == skin_cursor:
            pygame.draw.circle(screen, WHITE, (dx, dot_y), radius, 2)

    # Unlock progress
    prog_y = 440
    prog_title = font_small.render("UNLOCK PROGRESS", True, WHITE)
    screen.blit(prog_title, (WIDTH // 2 - prog_title.get_width() // 2, prog_y))

    for i, s in enumerate(SKINS):
        ey = prog_y + 30 + i * 28
        is_unlocked = s["name"] in unlocked_skins
        dot_col = s["color"] if is_unlocked else (50, 50, 60)
        pygame.draw.circle(screen, dot_col, (50, ey + 8), 6)
        nc = s["color"] if is_unlocked else (80, 80, 100)
        screen.blit(font_tiny.render(s["name"], True, nc), (65, ey))
        if is_unlocked:
            st = font_tiny.render("UNLOCKED", True, NEON_GREEN)
        else:
            pct = min(1.0, high_score / max(1, s["unlock"]))
            bar_x, bar_w, bar_h = 300, 120, 10
            pygame.draw.rect(screen, (40, 40, 40), (bar_x, ey + 3, bar_w, bar_h), border_radius=4)
            pygame.draw.rect(screen, s["color"], (bar_x, ey + 3, int(bar_w * pct), bar_h), border_radius=4)
            st = font_tiny.render(f"{high_score}/{s['unlock']}", True, (120, 120, 140))
        screen.blit(st, (430 - st.get_width(), ey))

    back = font_tiny.render("ESC / Tap top-left to go back", True, (80, 80, 100))
    screen.blit(back, (WIDTH // 2 - back.get_width() // 2, HEIGHT - 30))


# ===================
#  LEADERBOARD
# ===================
leaderboard_data = []
lb_source = "local"


def draw_leaderboard_screen():
    global menu_t
    menu_t += 1

    t = font_big.render("LEADERBOARD", True, GOLD)
    screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 30))

    src = "ONLINE" if FIREBASE_URL and lb_source == "online" else "LOCAL"
    src_col = NEON_GREEN if src == "ONLINE" else CYAN
    st = font_tiny.render(f"[ {src} ]", True, src_col)
    screen.blit(st, (WIDTH // 2 - st.get_width() // 2, 80))

    hy = 110
    hdr_bg = pygame.Surface((WIDTH - 40, 30), pygame.SRCALPHA)
    hdr_bg.fill((0, 255, 255, 30))
    screen.blit(hdr_bg, (20, hy))
    screen.blit(font_small.render("RANK", True, CYAN), (35, hy + 4))
    screen.blit(font_small.render("NAME", True, CYAN), (130, hy + 4))
    screen.blit(font_small.render("SCORE", True, CYAN), (370, hy + 4))
    pygame.draw.line(screen, (60, 60, 80), (20, hy + 32), (WIDTH - 20, hy + 32), 1)

    if not leaderboard_data:
        no = font_small.render("No scores yet!", True, (100, 100, 120))
        screen.blit(no, (WIDTH // 2 - no.get_width() // 2, 250))
        tip = font_tiny.render("Play a game to get on the board!", True, (80, 80, 100))
        screen.blit(tip, (WIDTH // 2 - tip.get_width() // 2, 285))
    else:
        for i, entry in enumerate(leaderboard_data[:10]):
            ey = 150 + i * 40
            rank = i + 1
            if i % 2 == 0:
                row_bg = pygame.Surface((WIDTH - 40, 36), pygame.SRCALPHA)
                row_bg.fill((255, 255, 255, 8))
                screen.blit(row_bg, (20, ey))
            if rank == 1:
                rc, medal = GOLD, "1st"
            elif rank == 2:
                rc, medal = (192, 192, 192), "2nd"
            elif rank == 3:
                rc, medal = (205, 127, 50), "3rd"
            else:
                rc, medal = WHITE, f"{rank}th"
            screen.blit(font_small.render(medal, True, rc), (35, ey + 8))
            screen.blit(font_small.render(entry.get("name", "???")[:12], True, WHITE), (130, ey + 8))
            sc_txt = font_small.render(str(entry.get("score", 0)), True, YELLOW)
            screen.blit(sc_txt, (420 - sc_txt.get_width(), ey + 8))

    stats_y = 570
    pygame.draw.line(screen, (60, 60, 80), (20, stats_y), (WIDTH - 20, stats_y), 1)
    your = font_small.render(f"Your Best: {high_score}", True, NEON_GREEN)
    screen.blit(your, (WIDTH // 2 - your.get_width() // 2, stats_y + 10))

    if FIREBASE_URL:
        tab = font_tiny.render("TAB: Switch Local/Online", True, (80, 80, 100))
        screen.blit(tab, (WIDTH // 2 - tab.get_width() // 2, HEIGHT - 50))

    back = font_tiny.render("ESC / Tap top-left to go back", True, (80, 80, 100))
    screen.blit(back, (WIDTH // 2 - back.get_width() // 2, HEIGHT - 25))


# ===================
#  NAME ENTRY
# ===================
player_name = ""
name_cursor_blink = 0


def draw_name_entry():
    global name_cursor_blink
    name_cursor_blink += 1

    dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dark.fill((0, 0, 0, 180))
    screen.blit(dark, (0, 0))

    go = font_big.render("GAME OVER", True, RED)
    screen.blit(go, (WIDTH // 2 - go.get_width() // 2, 120))

    sc = font_med.render(f"Score: {score}", True, WHITE)
    screen.blit(sc, (WIDTH // 2 - sc.get_width() // 2, 190))

    if score >= high_score and score > 0:
        nb = font_small.render("NEW BEST!", True, YELLOW)
        screen.blit(nb, (WIDTH // 2 - nb.get_width() // 2, 225))

    prompt = font_small.render("Enter your name:", True, CYAN)
    screen.blit(prompt, (WIDTH // 2 - prompt.get_width() // 2, 290))

    box_w, box_h = 300, 50
    box_x = WIDTH // 2 - box_w // 2
    box_y = 330
    pygame.draw.rect(screen, (15, 15, 40), (box_x, box_y, box_w, box_h), border_radius=8)
    pygame.draw.rect(screen, CYAN, (box_x, box_y, box_w, box_h), 2, border_radius=8)

    display_name = player_name
    if name_cursor_blink % 60 < 35:
        display_name += "|"
    name_txt = font_input.render(display_name, True, WHITE)
    screen.blit(name_txt, (box_x + 15, box_y + 10))

    cc = font_tiny.render(f"{len(player_name)}/12", True, (80, 80, 100))
    screen.blit(cc, (box_x + box_w - 45, box_y + box_h + 5))

    inst = font_small.render("Press ENTER to submit", True, NEON_GREEN)
    screen.blit(inst, (WIDTH // 2 - inst.get_width() // 2, 420))

    skip = font_tiny.render("Press ESC to skip", True, (80, 80, 100))
    screen.blit(skip, (WIDTH // 2 - skip.get_width() // 2, 455))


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
        glow_surf = pygame.Surface((350, 70), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_surf, (255, 0, 0, 50), (0, 0, 350, 70))
        screen.blit(glow_surf, (WIDTH // 2 - 175, int(gy) - 10))

        go = font_big.render("GAME OVER", True, RED)
        screen.blit(go, (WIDTH // 2 - go.get_width() // 2, int(gy)))

        bx, by2, bw, bh = WIDTH // 2 - 110, 310, 220, 110
        pygame.draw.rect(screen, (10, 10, 30), (bx, by2, bw, bh), border_radius=10)
        pygame.draw.rect(screen, (60, 60, 80), (bx, by2, bw, bh), 1, border_radius=10)

        sl = font_tiny.render("SCORE", True, (150, 150, 170))
        screen.blit(sl, (WIDTH // 2 - sl.get_width() // 2, by2 + 10))
        sv = font_big.render(f"{score}", True, WHITE)
        screen.blit(sv, (WIDTH // 2 - sv.get_width() // 2, by2 + 28))

        if score >= high_score and score > 0:
            ht = font_small.render("* NEW BEST! *", True, YELLOW)
        else:
            ht = font_small.render(f"Best: {high_score}", True, YELLOW)
        screen.blit(ht, (WIDTH // 2 - ht.get_width() // 2, by2 + 80))

        if go_timer % 60 < 40:
            r = font_small.render("Tap or SPACE to retry", True, CYAN)
            screen.blit(r, (WIDTH // 2 - r.get_width() // 2, 460))

        m = font_tiny.render("Press ESC for menu", True, (80, 80, 100))
        screen.blit(m, (WIDTH // 2 - m.get_width() // 2, 500))


# ===================
#  CHECK UNLOCKS
# ===================
def check_new_unlocks():
    global unlocked_skins
    new_unlocks = []
    for s in SKINS:
        if s["name"] not in unlocked_skins and high_score >= s["unlock"]:
            unlocked_skins.append(s["name"])
            new_unlocks.append(s["name"])
    if new_unlocks:
        show_notif(f"SKIN UNLOCKED: {new_unlocks[-1]}!", GOLD)
    save_data["unlocked_skins"] = unlocked_skins
    save_game(save_data)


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
    global notif_timer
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


# =============================
#   MAIN GAME LOOP (ASYNC)
# =============================
async def main():
    global state, menu_selection, score, high_score, ship_x, ship_y, ship_tilt
    global asteroids, particles, bullets, powerups, lives
    global ast_base_speed, spawn_rate, spawn_timer, game_time
    global shake, sh_x, sh_y, go_timer, powerup_timer
    global shield_active, shield_timer, can_shoot, gun_timer
    global slow_active, slow_timer, notif_timer
    global skin_cursor, selected_skin, unlocked_skins, save_data
    global player_name, name_cursor_blink, leaderboard_data, lb_source
    global menu_t, touch_active, joystick_dx, joystick_dy
    global joystick_touch_id, fire_pressed

    shoot_cooldown = 0

    while True:
        mouse_clicked = False
        mouse_pos = (0, 0)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            # --- TOUCH DETECTION ---
            if event.type == pygame.FINGERDOWN:
                touch_active = True
                fx = event.x * WIDTH
                fy = event.y * HEIGHT

                if state == STATE_PLAYING:
                    if point_in_circle(fx, fy, joystick_center[0], joystick_center[1], joystick_radius + 20):
                        joystick_touch_id = event.finger_id
                        dx_raw = fx - joystick_center[0]
                        dy_raw = fy - joystick_center[1]
                        dist = max(1, math.sqrt(dx_raw ** 2 + dy_raw ** 2))
                        joystick_dx = dx_raw / dist
                        joystick_dy = dy_raw / dist
                    elif point_in_circle(fx, fy, fire_center[0], fire_center[1], fire_radius + 15):
                        fire_pressed = True
                else:
                    mouse_clicked = True
                    mouse_pos = (int(fx), int(fy))

            if event.type == pygame.FINGERMOTION:
                if state == STATE_PLAYING and event.finger_id == joystick_touch_id:
                    fx = event.x * WIDTH
                    fy = event.y * HEIGHT
                    dx_raw = fx - joystick_center[0]
                    dy_raw = fy - joystick_center[1]
                    dist = max(1, math.sqrt(dx_raw ** 2 + dy_raw ** 2))
                    joystick_dx = dx_raw / dist
                    joystick_dy = dy_raw / dist

            if event.type == pygame.FINGERUP:
                if event.finger_id == joystick_touch_id:
                    joystick_touch_id = None
                    joystick_dx = 0.0
                    joystick_dy = 0.0
                fire_pressed = False

            # --- MOUSE (also works for touch in browser) ---
            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_clicked = True
                mouse_pos = event.pos

            if event.type == pygame.KEYDOWN:
                # --- MENU ---
                if state == STATE_MENU:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        menu_selection = (menu_selection - 1) % len(MENU_OPTIONS)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        menu_selection = (menu_selection + 1) % len(MENU_OPTIONS)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if menu_selection == 0:
                            reset_game()
                            state = STATE_PLAYING
                        elif menu_selection == 1:
                            skin_cursor = 0
                            state = STATE_SKINS
                        elif menu_selection == 2:
                            leaderboard_data = load_local_leaderboard()
                            lb_source = "local"
                            state = STATE_LEADERBOARD
                        elif menu_selection == 3:
                            pygame.quit()
                            sys.exit()

                elif state == STATE_SKINS:
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        skin_cursor = max(0, skin_cursor - 1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        skin_cursor = min(len(SKINS) - 1, skin_cursor + 1)
                    elif event.key == pygame.K_RETURN:
                        s = SKINS[skin_cursor]
                        if s["name"] in unlocked_skins:
                            selected_skin = s["name"]
                            save_data["selected_skin"] = selected_skin
                            save_game(save_data)
                            show_notif(f"Equipped: {selected_skin}", s["color"])
                    elif event.key == pygame.K_ESCAPE:
                        state = STATE_MENU

                elif state == STATE_LEADERBOARD:
                    if event.key == pygame.K_ESCAPE:
                        state = STATE_MENU
                    elif event.key == pygame.K_TAB and FIREBASE_URL:
                        if lb_source == "local":
                            leaderboard_data = fetch_leaderboard_online()
                            lb_source = "online"
                        else:
                            leaderboard_data = load_local_leaderboard()
                            lb_source = "local"

                elif state == STATE_NAME_ENTRY:
                    if event.key == pygame.K_RETURN:
                        if player_name.strip():
                            add_score_local(player_name.strip(), score)
                            submit_score_online(player_name.strip(), score)
                            if score > high_score:
                                high_score = score
                                save_data["high_score"] = high_score
                                save_game(save_data)
                            check_new_unlocks()
                        state = STATE_GAME_OVER
                        go_timer = 0
                    elif event.key == pygame.K_ESCAPE:
                        if score > high_score:
                            high_score = score
                            save_data["high_score"] = high_score
                            save_game(save_data)
                        check_new_unlocks()
                        state = STATE_GAME_OVER
                        go_timer = 0
                    elif event.key == pygame.K_BACKSPACE:
                        player_name = player_name[:-1]
                    else:
                        if len(player_name) < 12 and event.unicode.isprintable() and event.unicode != "":
                            player_name += event.unicode

                elif state == STATE_GAME_OVER:
                    if event.key == pygame.K_SPACE:
                        reset_game()
                        state = STATE_PLAYING
                    elif event.key == pygame.K_ESCAPE:
                        state = STATE_MENU

        # --- TOUCH/MOUSE HANDLING FOR MENUS ---
        if mouse_clicked:
            mx, my = mouse_pos
            if state == STATE_MENU:
                btn = get_menu_button_at(mx, my)
                if btn >= 0:
                    menu_selection = btn
                    if btn == 0:
                        reset_game()
                        state = STATE_PLAYING
                    elif btn == 1:
                        skin_cursor = 0
                        state = STATE_SKINS
                    elif btn == 2:
                        leaderboard_data = load_local_leaderboard()
                        lb_source = "local"
                        state = STATE_LEADERBOARD
                    elif btn == 3:
                        pygame.quit()
                        sys.exit()

            elif state == STATE_SKINS:
                if mx < 80 and my < 80:
                    state = STATE_MENU
                elif mx < WIDTH // 3:
                    skin_cursor = max(0, skin_cursor - 1)
                elif mx > WIDTH * 2 // 3:
                    skin_cursor = min(len(SKINS) - 1, skin_cursor + 1)
                else:
                    s = SKINS[skin_cursor]
                    if s["name"] in unlocked_skins:
                        selected_skin = s["name"]
                        save_data["selected_skin"] = selected_skin
                        save_game(save_data)
                        show_notif(f"Equipped: {selected_skin}", s["color"])

            elif state == STATE_LEADERBOARD:
                if mx < 80 and my < 80:
                    state = STATE_MENU

            elif state == STATE_GAME_OVER:
                if go_timer > 60:
                    reset_game()
                    state = STATE_PLAYING

        # --- BACKGROUND ---
        screen.fill(DARK_BG)
        draw_stars()

        # ====================
        #  MENU
        # ====================
        if state == STATE_MENU:
            draw_menu()
            draw_notif()

        elif state == STATE_SKINS:
            draw_skins_screen()
            draw_notif()

        elif state == STATE_LEADERBOARD:
            draw_leaderboard_screen()

        # ====================
        #  PLAYING
        # ====================
        elif state == STATE_PLAYING:
            game_time += 1

            # --- MOVEMENT (Keyboard + Touch) ---
            keys = pygame.key.get_pressed()
            dx = 0
            dy = 0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                dx = -ship_speed
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                dx = ship_speed
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                dy = -ship_speed
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                dy = ship_speed

            # Touch joystick input
            if joystick_touch_id is not None:
                dx += joystick_dx * ship_speed
                dy += joystick_dy * ship_speed

            if dx != 0 and dy != 0:
                length = math.sqrt(dx * dx + dy * dy)
                dx = dx / length * ship_speed
                dy = dy / length * ship_speed

            ship_x += dx
            ship_y += dy
            ship_x = max(SHIP_W // 2 + 15, min(WIDTH - SHIP_W // 2 - 15, ship_x))
            ship_y = max(SHIP_H, min(HEIGHT - SHIP_H, ship_y))

            target_tilt = max(-1, min(1, dx / ship_speed)) if ship_speed != 0 else 0
            ship_tilt += (target_tilt - ship_tilt) * 0.2

            # --- SHOOTING (Keyboard + Touch) ---
            should_fire = (can_shoot and keys[pygame.K_SPACE]) or (can_shoot and fire_pressed)
            if should_fire and shoot_cooldown <= 0:
                shoot_bullet(ship_x, ship_y)
                shoot_cooldown = 10
            if shoot_cooldown > 0:
                shoot_cooldown -= 1

            for b in bullets[:]:
                b["y"] -= BULLET_SPEED
                if b["y"] < -20:
                    bullets.remove(b)

            if game_time % 2 == 0:
                trail(ship_x, ship_y)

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

            spawn_timer += 1
            if spawn_timer >= spawn_rate:
                asteroids.append(spawn_asteroid())
                spawn_timer = 0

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
                            # UPDATE HIGH SCORE FIRST, THEN CHECK UNLOCKS
                            if score > high_score:
                                high_score = score
                                save_data["high_score"] = high_score
                                save_game(save_data)
                            check_new_unlocks()
                            player_name = ""
                            name_cursor_blink = 0
                            state = STATE_NAME_ENTRY
                        else:
                            show_notif(f"HULL DAMAGED! {lives} lives left", RED)
                            shield_active = True
                            shield_timer = 90
                        break

                if a["y"] > HEIGHT + 60:
                    asteroids.remove(a)
                    score += 1

            ast_base_speed = 3 + (score // 10) * 0.5
            spawn_rate = max(12, 40 - score // 4)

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
            draw_touch_controls()

        elif state == STATE_NAME_ENTRY:
            for a in asteroids:
                draw_asteroid(a)
            draw_name_entry()

        elif state == STATE_GAME_OVER:
            update_shake()
            draw_game_over()

        pygame.display.flip()
        clock.tick(FPS)
        await asyncio.sleep(0)

asyncio.run(main())
