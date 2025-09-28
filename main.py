import pygame, sys, random, math,asyncio
pygame.init()

# ---------------------------- Window / Core ----------------------------
WIDTH, HEIGHT = 1000, 600
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Sacrifices Must Be Done — Bridge & Choices")
CLOCK = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 18)
BIG  = pygame.font.SysFont("consolas", 34)
SMALL= pygame.font.SysFont("consolas", 14)

# ---------------------------- Colors ----------------------------
GROUND_COLOR = (28, 38, 48)
WATER_COLOR  = (18, 24, 33)
LEFT_GRASS   = (55, 85, 65)
RIGHT_GRASS  = (65, 85, 55)
BRIDGE_BASE  = (110,110,110)
BRIDGE_FILL  = (200, 200, 210)
UI_COLOR     = (240, 240, 240)
DANGER       = (225, 90, 90)
OK           = (110, 200, 130)
ACCENT       = (120, 170, 255)
GOLD         = (220, 190, 70)
PURPLE       = (150,120,220)

# Extra palette for icons
FIRE_OUTER   = (255, 140, 40)
FIRE_MID     = (255, 185, 70)
FIRE_INNER   = (255, 235, 140)
HAT_DARK     = (110, 80, 180)
HAT_BAND     = (240, 210, 80)
STORE_BODY   = (210, 220, 230)
STORE_ROOF   = (200, 70, 70)
STORE_DOOR   = (110, 140, 170)
PLAYER_CLOAK = (70, 100, 160)
PLAYER_HEAD  = (235, 240, 255)
LANTERN_CORE = (255, 230, 140)

# ---------------------------- World Layout ----------------------------
left_land  = pygame.Rect(0, 120, 420, 360)
right_land = pygame.Rect(580, 120, WIDTH-580, 360)
gap_rect   = pygame.Rect(left_land.right, 120, right_land.left - left_land.right, 360)

bridge_y_top, bridge_y_bottom = 255, 325
bridge_outline = pygame.Rect(gap_rect.x, bridge_y_top, gap_rect.w, bridge_y_bottom - bridge_y_top)

bridge_progress_px = 0
bridge_required_px = gap_rect.w

gate_rect = pygame.Rect(right_land.left + 100, bridge_y_top-26, 40, 150)
mother    = pygame.Rect(right_land.x + 220, 270, 28, 28)

braziers = [
    {"rect": pygame.Rect(80, 160, 24, 24), "lit": False},
    {"rect": pygame.Rect(320, 420, 24, 24), "lit": False},
    {"rect": pygame.Rect(760, 160, 24, 24), "lit": False},
]
blessing_active = False
blessing_multiplier = 1.4

# ---------------------------- Tide ----------------------------
TIDE_PERIOD_MS = 14000       # full cycle length
TIDE_CALM_MS   = 4800        # calm window length
TIDE_DECAY_PX_PER_SEC = 12   # bridge erodes when roaring

def tide_is_calm(now_ms):
    return (now_ms % TIDE_PERIOD_MS) < TIDE_CALM_MS

def tide_multiplier(now_ms):
    return 1.0 if tide_is_calm(now_ms) else 0.2

# ---------------------------- Shape helpers ----------------------------
def draw_fire_icon(surf, rect, t_ms):
    cx, cy = rect.center
    w, h = rect.w, rect.h
    flick = math.sin((t_ms*0.008) + cx*0.1) * (h*0.06)
    pts_outer = [(cx, cy - h*0.48 + flick),(cx + w*0.34, cy - h*0.12),
                 (cx + w*0.22, cy + h*0.30),(cx, cy + h*0.42),
                 (cx - w*0.22, cy + h*0.30),(cx - w*0.34, cy - h*0.12)]
    pygame.draw.polygon(surf, FIRE_OUTER, [(int(x),int(y)) for x,y in pts_outer])
    pts_mid = [(cx, cy - h*0.32 + flick*0.8),(cx + w*0.22, cy - h*0.06),
               (cx + w*0.14, cy + h*0.18),(cx, cy + h*0.28),
               (cx - w*0.14, cy + h*0.18),(cx - w*0.22, cy - h*0.06)]
    pygame.draw.polygon(surf, FIRE_MID, [(int(x),int(y)) for x,y in pts_mid])
    pygame.draw.circle(surf, FIRE_INNER, (cx, int(cy+h*0.06)), max(2, int(min(w,h)*0.14)))

def draw_hat_icon(surf, rect):
    x, y, w, h = rect
    cx = x + w//2
    brim = pygame.Rect(x - int(w*0.1), y + int(h*0.6), int(w*1.2), int(h*0.22))
    pygame.draw.ellipse(surf, HAT_DARK, brim)
    cone_pts = [(cx, y + int(h*0.05)),(x + int(w*0.85), y + int(h*0.6)),(x + int(w*0.15), y + int(h*0.6))]
    pygame.draw.polygon(surf, HAT_DARK, cone_pts)
    band_rect = pygame.Rect(x + int(w*0.22), y + int(h*0.46), int(w*0.56), int(h*0.08))
    pygame.draw.rect(surf, HAT_BAND, band_rect, border_radius=3)

def draw_store_icon(surf, rect):
    x, y, w, h = rect
    body = pygame.Rect(x + int(w*0.05), y + int(h*0.30), int(w*0.90), int(h*0.65))
    pygame.draw.rect(surf, STORE_BODY, body, border_radius=4)
    pygame.draw.rect(surf, (80, 90, 110), body, width=2, border_radius=4)
    roof_pts = [(x, y + int(h*0.30)),(x + w, y + int(h*0.30)),(x + int(w*0.90), y + int(h*0.14)),(x + int(w*0.10), y + int(h*0.14))]
    pygame.draw.polygon(surf, STORE_ROOF, roof_pts)
    stripes = 5
    stripe_w = body.w // stripes
    for i in range(stripes):
        col = (235, 235, 235) if i%2 else (230, 120, 120)
        r = pygame.Rect(body.x + i*stripe_w, body.y - int(h*0.10), stripe_w, int(h*0.10))
        pygame.draw.rect(surf, col, r)
    door = pygame.Rect(body.x + int(body.w*0.65), body.y + int(body.h*0.40), int(body.w*0.20), int(body.h*0.45))
    win  = pygame.Rect(body.x + int(body.w*0.15), body.y + int(body.h*0.35), int(body.w*0.28), int(body.h*0.30))
    pygame.draw.rect(surf, STORE_DOOR, door, border_radius=3)
    pygame.draw.rect(surf, (170, 200, 220), win, border_radius=3)

def draw_player_icon(surf, rect, t_ms):
    x, y, w, h = rect
    cx, cy = rect.center
    pts = [(cx, y + int(h*0.10)),(x + int(w*0.85), y + int(h*0.95)),(x + int(w*0.15), y + int(h*0.95))]
    pygame.draw.polygon(surf, PLAYER_CLOAK, pts)
    pygame.draw.circle(surf, PLAYER_HEAD, (cx, y + int(h*0.20)), max(3, int(min(w,h)*0.18)))
    lx, ly = cx + int(w*0.35), y + int(h*0.55)
    glow_r = max(6, int(min(w, h)*0.70))
    pulse = 20 + int(12*math.sin(t_ms*0.01))
    glow = pygame.Surface((glow_r*2, glow_r*2), pygame.SRCALPHA)
    pygame.draw.circle(glow, (255, 220, 130, 60 + pulse//2), (glow_r, glow_r), glow_r)
    surf.blit(glow, (lx - glow_r, ly - glow_r), special_flags=pygame.BLEND_PREMULTIPLIED)
    pygame.draw.circle(surf, LANTERN_CORE, (lx, ly), max(3, int(min(w,h)*0.12)))
    pygame.draw.line(surf, (230, 200, 120), (cx + int(w*0.10), y + int(h*0.55)), (lx, ly), 2)

# ---------------------------- Player & Companion ----------------------------
class Entity:
    def __init__(self, x,y,w,h,color):
        self.rect = pygame.Rect(x,y,w,h)
        self.color = color
        self.vx = self.vy = 0
    def draw(self):
        pygame.draw.rect(SCREEN, self.color, self.rect, border_radius=4)

class Player(Entity):
    def __init__(self, x,y):
        super().__init__(x,y, 24,24, (220,230,255))
        self.speed = 3.0
        self.stamina = 100
        self.max_stamina = 100
        self.health = 100
        self.time_penalty = 0
        self.coins = 3
        self.stones = 2
        self.herbs  = 1
        self.key_gate = False
        self.has_blessing = False
        self.companion = None
        self.dash_cd = 0
    def move(self, dx, dy):
        new_x = self.rect.x + dx
        if can_cross_at(new_x, self.rect.y, self.rect.w, self.rect.h):
            self.rect.x = int(new_x)
        new_y = self.rect.y + dy
        if can_cross_at(self.rect.x, new_y, self.rect.w, self.rect.h):
            self.rect.y = int(new_y)
    def dash(self, dirx, diry):
        if self.dash_cd>0 or self.stamina < 20: return
        mag = math.hypot(dirx, diry) or 1
        step = 28
        dx, dy = (dirx/mag)*step, (diry/mag)*step
        for _ in range(4):
            new_x = self.rect.x + dx/4
            if can_cross_at(new_x, self.rect.y, self.rect.w, self.rect.h):
                self.rect.x = int(new_x)
            new_y = self.rect.y + dy/4
            if can_cross_at(self.rect.x, new_y, self.rect.w, self.rect.h):
                self.rect.y = int(new_y)
        self.stamina = max(0, self.stamina-20)
        self.dash_cd = 40
    def draw(self):
        draw_player_icon(SCREEN, self.rect, pygame.time.get_ticks())

class Companion(Entity):
    def __init__(self, x,y):
        super().__init__(x,y, 20,20, (255,220,200))
        self.follow = True
        self.morale = 100
    def update(self, target):
        if not self.follow: return
        tx, ty = target.rect.center
        cx, cy = self.rect.center
        dx, dy = tx - cx, ty - cy
        dist = math.hypot(dx, dy)
        if dist > 36:
            step = 2.4
            self.rect.x += int((dx/dist)*step)
            self.rect.y += int((dy/dist)*step)

# ---------------------------- NPCs & Enemies ----------------------------
class NPC(Entity):
    def __init__(self, x,y,w,h,color,name,lines):
        super().__init__(x,y,w,h,color)
        self.name=name
        self.lines=lines
        self.cooldown=0
    def talk(self):
        if self.cooldown>0: return None
        self.cooldown=25
        return random.choice(self.lines)

class Merchant(NPC):
    def __init__(self, x,y):
        lines=[
            "Gold for goods. Herbs or keys—choose wisely.",
            "Blessings are nice, but coins are nicer.",
            "Trade fair. No refunds."
        ]
        super().__init__(x,y, 28,28, GOLD, "Merchant", lines)
    def draw(self):
        draw_store_icon(SCREEN, self.rect)

class Sage(NPC):
    def __init__(self, x,y):
        lines=[
            "Light the three braziers to bless your path.",
            "Sacrifice when the river calms; else the waters take it back.",
            "The bridge listens to timing, not just intent."
        ]
        super().__init__(x,y, 26,30, PURPLE, "Sage", lines)
    def draw(self):
        draw_hat_icon(SCREEN, self.rect)

class Enemy(Entity):
    def __init__(self, path_points, speed=1.7):
        x,y = path_points[0]
        super().__init__(x,y, 22,22, (220,110,110))
        self.path = path_points
        self.i = 0
        self.speed = speed
    def update(self):
        tx, ty = self.path[self.i]
        dx, dy = tx - self.rect.x, ty - self.rect.y
        d = math.hypot(dx, dy) or 1
        step = min(self.speed, d)
        self.rect.x += int(dx/d*step)
        self.rect.y += int(dy/d*step)
        if d <= 2:
            self.i = (self.i+1) % len(self.path)
    def draw(self):
        draw_fire_icon(SCREEN, self.rect, pygame.time.get_ticks())

# ---------------------------- UI helpers ----------------------------
def label(text, x, y, anchor="topleft", color=UI_COLOR, font=FONT):
    surf = font.render(text, True, color)
    rect = surf.get_rect()
    setattr(rect, anchor, (x, y))
    SCREEN.blit(surf, rect)

def draw_panel(rect, fill=(25,25,30), outline=(80,80,90)):
    pygame.draw.rect(SCREEN, fill, rect, border_radius=8)
    pygame.draw.rect(SCREEN, outline, rect, width=2, border_radius=8)

# ---------------------------- Bridge / Logic ----------------------------
def can_cross_at(x, y, w, h):
    rect = pygame.Rect(int(x), int(y), int(w), int(h))
    if not rect.colliderect(gap_rect):
        return True
    in_band = (rect.bottom > bridge_y_top) and (rect.top < bridge_y_bottom)
    if not in_band: return False
    if bridge_progress_px >= bridge_required_px:
        return True
    filled_right_x = gap_rect.x + min(bridge_progress_px, bridge_required_px)
    inside_gap = rect.clip(gap_rect)
    return inside_gap.right <= filled_right_x + 1

def sacrifice_bridge(amount_px):
    global bridge_progress_px
    bridge_progress_px = max(0, min(bridge_progress_px + amount_px, bridge_required_px))

# ---------------------------- Menus & Interactions ----------------------------
menu_open = None
menu_message = ""
dialog_text = ""
dialog_timer = 0

def near(a: pygame.Rect, b: pygame.Rect, px=28):
    inflate = b.inflate(px, px)
    return a.colliderect(inflate)

def open_sacrifice_menu_if_possible(player):
    global menu_open, menu_message
    near_left_edge = abs(player.rect.right - gap_rect.left) <= 36
    in_band = (player.rect.centery >= bridge_y_top) and (player.rect.centery <= bridge_y_bottom)
    if near_left_edge and in_band and bridge_progress_px < bridge_required_px:
        menu_open = "sacrifice"
        menu_message = ""

# sacrifice logic (uses tide + blessing; companion requires puzzle timing)
def apply_sacrifice(player, choice):
    global menu_message
    now = pygame.time.get_ticks()
    tide_mult = tide_multiplier(now)
    def boost(px):
        base = px * tide_mult
        if player.has_blessing: base *= blessing_multiplier
        return int(base)
    all_lit = sum(1 for b in braziers if b["lit"]) == 3

    if choice == 1:              # Health → bridge
        if player.health >= 25:
            player.health -= 20
            sacrifice_bridge(boost(35))
            menu_message = "You bleed into the river."
        else:
            menu_message = "Not enough health!"
    elif choice == 2:            # Stones → bridge (rarer; merchant doesn't sell)
        if player.stones >= 1:
            player.stones -= 1
            sacrifice_bridge(boost(60))
            menu_message = "Stone sinks; spans rise."
        else:
            menu_message = "No stones!"
    elif choice == 3:            # Time penalty
        player.time_penalty += 12
        sacrifice_bridge(boost(20))
        menu_message = "Hours pass like pebbles."
    elif choice == 4:            # Companion → big push only with puzzle + CALM
        if player.companion:
            if all_lit and tide_is_calm(now):
                sacrifice_bridge(min(int(gap_rect.w * 0.60), gap_rect.w - bridge_progress_px))
                player.companion = None
                menu_message = "They step into the current. The river yields."
            else:
                sacrifice_bridge(boost(80))  # consolation
                player.companion = None
                menu_message = "A hard choice at the wrong time… little gain."
        else:
            menu_message = "You are alone."
    elif choice == 5:            # Herb → heal
        if player.herbs >= 1:
            player.herbs -= 1
            player.health = min(100, player.health + 30)
            menu_message = "You feel warmer."
        else:
            menu_message = "No herbs."
    elif choice == 6:            # Coin offering does nothing here
        menu_message = "The river wants timing, not coin."

def open_merchant():
    global menu_open, menu_message
    menu_open = "merchant"; menu_message = ""

def apply_merchant(player, choice):
    global menu_message
    if choice == 1:  # 1 coin → 1 herb
        if player.coins >= 1:
            player.coins -= 1
            player.herbs += 1
            menu_message = "Bought 1 herb."
        else:
            menu_message = "Need 1 coin."
    elif choice == 2:  # 2 coins → Gate Key
        if player.coins >= 2:
            player.coins -= 2
            player.key_gate = True
            menu_message = "Purchased gate key."
        else:
            menu_message = "Need 2 coins."

def open_sage():
    global menu_open, menu_message
    menu_open = "sage"; menu_message = ""

def apply_sage(player, choice):
    global menu_message, blessing_active
    if choice == 1:
        unlit = sum(1 for b in braziers if not b["lit"])
        if unlit == 0:
            player.has_blessing = True
            blessing_active = True
            menu_message = "The flame favors you. Sacrifice when CALM."
        else:
            menu_message = f"Light {unlit} braziers."
    elif choice == 2:
        if sum(1 for b in braziers if b["lit"]) >= 2:
            player.health = min(100, player.health + 10)
            menu_message = "Sage soothes your wounds."
        else:
            menu_message = "Bring more light first."

def open_companion_menu(player):
    global menu_open, menu_message
    if player.companion:
        menu_open = "companion"; menu_message = ""
    else:
        menu_message = "You travel alone."

# ---------------------------- World Setup ----------------------------
player   = Player(240, 280)
comp     = Companion(200, 300)
player.companion = comp

merchant = Merchant(150, left_land.bottom - 44)
sage     = Sage(left_land.right - 50, left_land.top + 20)

coins_on_ground = [
    pygame.Rect(120, 480, 12,12),
    pygame.Rect(360, 180, 12,12),
    pygame.Rect(640, 460, 12,12)
]

enemies = [
    Enemy([(120,230),(200,230),(200,360),(120,360)]),
    Enemy([(860,220),(700,220),(700,360),(860,360)], speed=2.0),
]

# ---------------------------- Game State ----------------------------
game_state   = "title"   # "title" | "playing" | "void_end" | "win"
penalty_text = ""

# --- NEW: Help button to return to title (instructions) ---
HELP_BTN = pygame.Rect(WIDTH - 160, 10, 150, 34)

def draw_help_button():
    draw_panel(HELP_BTN, fill=(35,40,55), outline=(90,100,120))
    label("How to Play (H)", HELP_BTN.centerx, HELP_BTN.centery-1, "center", color=UI_COLOR, font=SMALL)

def go_to_title():
    global game_state, menu_open, dialog_text
    menu_open = None
    dialog_text = ""
    game_state = "title"

# ---------------------------- Void penalties ----------------------------
def apply_void_penalties():
    global penalty_text
    player.stones      = max(0, player.stones - 1)
    player.max_stamina = max(50, player.max_stamina - 10)
    player.speed       = max(2.5, player.speed - 0.2)
    player.health      = max(0,  player.health - 15)
    player.stamina     = min(player.stamina, player.max_stamina)
    penalty_text = f"END — The river reclaimed the bridge.\n-1 Stone (now {player.stones}) | -10 Max STA | -0.2 Speed | -15 HP"

def player_supported_now():
    r = player.rect
    if not r.colliderect(gap_rect):
        return True
    return can_cross_at(r.x, r.y, r.w, r.h)

# ---------------------------- Drawing ----------------------------
def draw_world():
    SCREEN.fill(GROUND_COLOR)
    pygame.draw.rect(SCREEN, WATER_COLOR, gap_rect, border_radius=4)
    pygame.draw.rect(SCREEN, LEFT_GRASS,  left_land,  border_radius=6)
    pygame.draw.rect(SCREEN, RIGHT_GRASS, right_land, border_radius=6)

    pygame.draw.rect(SCREEN, BRIDGE_BASE, bridge_outline, width=2, border_radius=4)
    if bridge_progress_px>0:
        fill_w = max(0, min(int(bridge_progress_px), bridge_required_px))
        fill_rect = pygame.Rect(gap_rect.x, bridge_y_top, fill_w, bridge_y_bottom-bridge_y_top)
        pygame.draw.rect(SCREEN, BRIDGE_FILL, fill_rect, border_radius=4)

    for b in braziers:
        c = (255,170,60) if b["lit"] else (120, 95, 60)
        pygame.draw.rect(SCREEN, c, b["rect"], border_radius=5)
        if b["lit"]:
            fx, fy = b["rect"].center
            pygame.draw.circle(SCREEN, (255,210,120), (fx,fy-10), 5)

    pygame.draw.rect(SCREEN, (140,140,160), gate_rect, border_radius=4)
    pygame.draw.rect(SCREEN, (255,230,230), mother, border_radius=4)
    label("Mother", mother.centerx, mother.top-22, "center", color=UI_COLOR, font=SMALL)

    for c in coins_on_ground:
        pygame.draw.rect(SCREEN, GOLD, c, border_radius=3)

    for e in enemies: e.draw()
    merchant.draw(); sage.draw()
    if player.companion: player.companion.draw()
    player.draw()

def draw_hud(now_ms):
    pct = int(100*min(bridge_progress_px,bridge_required_px)/bridge_required_px)
    y = 8
    label(f"HP: {player.health}", 10, y); y+=20
    label(f"STA: {int(player.stamina)}/{int(player.max_stamina)}", 10, y); y+=20
    label(f"Speed: {player.speed:.1f}", 10, y); y+=20
    label(f"Coins: {player.coins}  Stones: {player.stones}  Herbs: {player.herbs}", 10, y); y+=20
    label(f"Bridge: {pct}%", 10, y, color=OK if pct>=100 else ACCENT); y+=20

    calm = tide_is_calm(now_ms)
    label(f"River: {'CALM' if calm else 'ROARING'}", 10, y, color=(OK if calm else DANGER)); y+=20

    # tide progress bar
    x0, w = 10, 180
    phase = (now_ms % TIDE_PERIOD_MS) / TIDE_PERIOD_MS
    pygame.draw.rect(SCREEN, (70,80,95), pygame.Rect(x0, y, w, 10), border_radius=3)
    pygame.draw.rect(SCREEN, (160,180,210), pygame.Rect(x0, y, int(w*phase), 10), border_radius=3)
    y += 18

    if player.has_blessing: label("Blessing active (sacrifices stronger)", 10, y, color=PURPLE); y+=20
    if player.key_gate:     label("Gate Key obtained", 10, y, color=GOLD)

def draw_menu():
    if menu_open == "sacrifice":
        panel = pygame.Rect(0,0,800,400); panel.center=(WIDTH//2, HEIGHT//2)
        draw_panel(panel)
        label("Choose your sacrifice (CALM water is best)", panel.centerx, panel.top+12, "midtop", color=ACCENT, font=BIG)
        y = panel.top+64
        label("[1] Health -20      → bridge +35 px", panel.left+22, y); y+=28
        label("[2] Stone  -1       → bridge +60 px", panel.left+22, y); y+=28
        label("[4] Companion → big push IF 3 braziers lit & CALM", panel.left+22, y, color=DANGER); y+=28
        label("[5] Use Herb (+30 HP)", panel.left+22, y); y+=28
        label("[ESC] Cancel", panel.left+22, panel.bottom-34, color=(180,180,180))
        if menu_message: label(menu_message, panel.right-20, panel.bottom-34, "topright", color=DANGER)

    elif menu_open == "merchant":
        panel = pygame.Rect(0,0,520,190); panel.center=(WIDTH//2, HEIGHT//2)
        draw_panel(panel)
        label("Merchant", panel.centerx, panel.top+12, "midtop", color=GOLD, font=BIG)
        y = panel.top+64
        label("[1] 1 coin → 1 herb", panel.left+22, y); y+=28
        label("[2] 2 coins → Gate Key", panel.left+22, y); y+=28
        label("[ESC] Leave", panel.left+22, panel.bottom-34, color=(180,180,180))
        if menu_message: label(menu_message, panel.right-20, panel.bottom-34, "topright", color=DANGER)

    elif menu_open == "sage":
        panel = pygame.Rect(0,0,600,200); panel.center=(WIDTH//2, HEIGHT//2)
        draw_panel(panel)
        label("Sage of Embers", panel.centerx, panel.top+12, "midtop", color=PURPLE, font=BIG)
        y = panel.top+64
        label("Light all 3 braziers. Claim blessing. Sacrifice when CALM.", panel.left+22, y); y+=26
        label("[1] Claim Blessing   [2] Gentle heal (if ≥2 lit)", panel.left+22, y+26)
        label("[ESC] Leave", panel.left+22, panel.bottom-34, color=(180,180,180))
        if menu_message: label(menu_message, panel.right-20, panel.bottom-34, "topright", color=DANGER)

    elif menu_open == "companion":
        panel = pygame.Rect(0,0,520,190); panel.center=(WIDTH//2, HEIGHT//2)
        draw_panel(panel)
        label("Companion", panel.centerx, panel.top+12, "midtop", color=UI_COLOR, font=BIG)
        y = panel.top+64
        label("[F] Toggle follow / wait", panel.left+22, y); y+=26
        label("They recover morale when resting.", panel.left+22, y)
        label("[ESC] Close", panel.left+22, panel.bottom-34, color=(180,180,180))

def draw_title_overlay():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0,0,0,180))
    SCREEN.blit(overlay,(0,0))
    label("SACRIFICES MUST BE DONE", WIDTH//2, 90, "center", color=ACCENT, font=BIG)
    y = 140
    lines = [
        "Goal: Complete the bridge and reach your mother on the right bank.",
        "The river has TIDES. Sacrifice during CALM water for full effect.",
        "Light 3 braziers, then ask the Sage for a blessing (boosts sacrifices).",
        "Merchant: buy Herbs (heal) or a Gate Key. No stones for sale!",
        "Companion: a great sacrifice only works if ALL braziers are lit AND it is CALM.",
        "",
        "Controls:",
        "  Move: WASD / Arrows   •   Dash: Shift",
        "  Interact: E (edge for sacrifices, on NPCs, on braziers)   •   Talk to companion: R",
        "  Help / Instructions button (top-right) or press H to revisit this screen.",
        "  In sacrifice menu: press number keys [1..6]",
        "",
        "Press ENTER to begin."
    ]
    for ln in lines:
        label(ln, WIDTH//2, y, "center", color=UI_COLOR); y += 24

def draw_void_end_overlay():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0,0,0,210))
    SCREEN.blit(overlay,(0,0))
    label("END", WIDTH//2, HEIGHT//2-70, "center", color=DANGER, font=BIG)
    for i, ln in enumerate(penalty_text.split("\n")):
        label(ln, WIDTH//2, HEIGHT//2-20 + i*22, "center", color=UI_COLOR)
    label("Press ENTER to continue.", WIDTH//2, HEIGHT//2+60, "center", color=ACCENT)

# ---------------------------- Game Loop ----------------------------
async def main():
    global menu_open, dialog_text, dialog_timer, bridge_progress_px, game_state

    win = False
    ending = None

    while True:
        dt = CLOCK.tick(60)
        now = pygame.time.get_ticks()

        # -------- INPUT --------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            # NEW: mouse click on help button (any state except already in title)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if game_state != "title" and HELP_BTN.collidepoint(event.pos):
                    go_to_title()

            if event.type == pygame.KEYDOWN:
                # NEW: keyboard shortcut to instructions
                if event.key == pygame.K_h and game_state != "title":
                    go_to_title()
                if game_state == "title":
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        game_state = "playing"
                elif game_state == "void_end":
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        # respawn on left bank
                        player.rect.topleft = (240, 280)
                        menu_open = None
                        dialog_text = ""
                        game_state = "playing"
                elif win:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()
                else:  # playing
                    if menu_open == "sacrifice":
                        if event.key == pygame.K_ESCAPE: menu_open=None
                        elif event.key == pygame.K_1: apply_sacrifice(player,1)
                        elif event.key == pygame.K_2: apply_sacrifice(player,2)
                        elif event.key == pygame.K_3: apply_sacrifice(player,3)
                        elif event.key == pygame.K_4: apply_sacrifice(player,4)
                        elif event.key == pygame.K_5: apply_sacrifice(player,5)
                        elif event.key == pygame.K_6: apply_sacrifice(player,6)
                    elif menu_open == "merchant":
                        if event.key == pygame.K_ESCAPE: menu_open=None
                        elif event.key == pygame.K_1: apply_merchant(player,1)
                        elif event.key == pygame.K_2: apply_merchant(player,2)
                    elif menu_open == "sage":
                        if event.key == pygame.K_ESCAPE: menu_open=None
                        elif event.key == pygame.K_1: apply_sage(player,1)
                        elif event.key == pygame.K_2: apply_sage(player,2)
                    elif menu_open == "companion":
                        if event.key == pygame.K_ESCAPE: menu_open=None
                        elif event.key == pygame.K_f and player.companion:
                            player.companion.follow = not player.companion.follow
                    else:
                        if event.key == pygame.K_e:
                            if near(player.rect, pygame.Rect(gap_rect.left-4, bridge_y_top, 4, bridge_y_bottom-bridge_y_top)):
                                if bridge_progress_px < bridge_required_px:
                                    open_sacrifice_menu_if_possible(player)
                            elif near(player.rect, merchant.rect):
                                open_merchant()
                                dialog("Merchant: Herbs and keys only.")
                            elif near(player.rect, sage.rect):
                                open_sage()
                                dialog("Sage: Wait for CALM water to offer.")
                            else:
                                for b in braziers:
                                    if near(player.rect, b["rect"], 14):
                                        if not b["lit"]:
                                            b["lit"] = True
                                            dialog("You light a brazier. The air warms.")
                                        else:
                                            dialog("This brazier already burns.")
                                        break
                        if event.key == pygame.K_r:
                            if player.companion and near(player.rect, player.companion.rect, 20):
                                open_companion_menu(player)

        keys = pygame.key.get_pressed()

        # -------- UPDATE (only in playing) --------
        if game_state == "playing" and not win:
            # Movement
            if menu_open is None:
                dx = dy = 0
                if keys[pygame.K_a] or keys[pygame.K_LEFT]:  dx -= player.speed
                if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += player.speed
                if keys[pygame.K_w] or keys[pygame.K_UP]:    dy -= player.speed
                if keys[pygame.K_s] or keys[pygame.K_DOWN]:  dy += player.speed
                if (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) and (dx or dy):
                    player.dash(dx, dy)
                player.move(dx, dy)

            # stamina regen / dash cooldown / companion morale influence
            if player.dash_cd>0: player.dash_cd -= 1
            regen = 0.25 if (player.companion and player.companion.follow) else 0.35
            player.stamina = min(player.max_stamina, player.stamina + regen)

            # Companion
            if player.companion:
                player.companion.update(player)
                moving = keys[pygame.K_a] or keys[pygame.K_d] or keys[pygame.K_w] or keys[pygame.K_s]
                if moving and player.companion.follow:
                    player.companion.morale = max(0, player.companion.morale - 0.02)
                else:
                    player.companion.morale = min(100, player.companion.morale + 0.05)

            # Enemies
            for e in enemies:
                e.update()
                if player.rect.colliderect(e.rect):
                    player.health -= 0.25

            # Coins
            for c in coins_on_ground[:]:
                if player.rect.colliderect(c):
                    coins_on_ground.remove(c)
                    player.coins += 1
                    dialog("+1 coin")

            # Gate
            if player.rect.colliderect(gate_rect):
                if not (player.key_gate or bridge_progress_px >= bridge_required_px):
                    if player.rect.centerx < gate_rect.centerx:
                        player.rect.right = gate_rect.left
                    else:
                        player.rect.left = gate_rect.right
                    dialog("A locked gate bars the way. Buy a key or finish the bridge.")

            # Tide decay
            if not tide_is_calm(now) and bridge_progress_px > 0:
                bridge_progress_px = max(0, bridge_progress_px - TIDE_DECAY_PX_PER_SEC * (dt/1000))

            # VOID check
            if not player_supported_now():
                apply_void_penalties()
                game_state = "void_end"

            # Win
            if player.rect.colliderect(mother):
                win = True
                game_state = "win"
                ending = "with_companion" if player.companion else "alone"

            # Dialog cooldown
            if dialog_timer>0: dialog_timer -= 1

        # -------- RENDER --------
        draw_world()
        draw_hud(now)
        draw_context_prompts()

        if menu_open and game_state == "playing":
            draw_menu()

        if game_state == "title":
            draw_title_overlay()

        if game_state == "void_end":
            draw_void_end_overlay()

        if game_state == "win":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,0,160)); SCREEN.blit(overlay,(0,0))
            label("You crossed alone." if player.companion is None else
                  "You crossed together. Some bridges are built, others are kept.",
                  WIDTH//2, HEIGHT//2-30, "center", color=(DANGER if player.companion is None else OK), font=BIG)
            label("Press ESC to quit.", WIDTH//2, HEIGHT//2+20, "center", color=UI_COLOR)

        # Draw the help button on top (except on the title itself)
        if game_state != "title":
            draw_help_button()

        pygame.display.flip()
        await asyncio.sleep(0)

def dialog(text):
    global dialog_text, dialog_timer
    dialog_text = text
    dialog_timer = 180

def draw_context_prompts():
    if menu_open or game_state != "playing":
        return
    if near(player.rect, pygame.Rect(gap_rect.left-4, bridge_y_top, 4, bridge_y_bottom-bridge_y_top)) and bridge_progress_px < bridge_required_px:
        label("Press [E] to make a sacrifice…", player.rect.centerx, player.rect.top-20, "center", color=ACCENT)
    if near(player.rect, merchant.rect):
        label("Press [E] to Trade", merchant.rect.centerx, merchant.rect.top-24, "center", color=GOLD)
    if near(player.rect, sage.rect):
        label("Press [E] to speak to the Sage", sage.rect.centerx, sage.rect.top-24, "center", color=PURPLE)
    for b in braziers:
        if near(player.rect, b["rect"], 14):
            label("Press [E] to light brazier", b["rect"].centerx, b["rect"].top-22, "center", color=(255,170,60))
    if player.companion and near(player.rect, player.companion.rect, 20):
        label("Press [R] to talk to companion", player.companion.rect.centerx, player.companion.rect.top-20, "center", color=UI_COLOR)

# ---------------------------- Run ----------------------------
if __name__ == "__main__":
    asyncio.run(main())
