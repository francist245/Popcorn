"""
POPCORN - Battle Royale Kernel Arena!
By Toby | Built with Pygame
21 kernels enter... only 1 survives!
Dodge butter, salt, fire and microwaves!
"""

import pygame
import random
import math
import sys
import time

pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

# ============================================================
# CONSTANTS
# ============================================================
WIDTH, HEIGHT = 1100, 800
FPS = 60
ROUND_TIME = 5 * 60 * 60  # 5 minutes in frames

# Colors
COL_BG = (30, 20, 15)
COL_ARENA = (60, 45, 30)
COL_BORDER = (100, 70, 40)

# Kernel types with abilities
KERNEL_TYPES = [
    {"name": "SHIELD", "color": (80, 160, 255), "desc": "Bubble shield blocks one hit!",
     "cooldown": 480, "icon_color": (100, 180, 255)},
    {"name": "HEAL", "color": (80, 220, 80), "desc": "Eat a projectile to heal!",
     "cooldown": 360, "icon_color": (100, 255, 100)},
    {"name": "DASH", "color": (255, 180, 50), "desc": "Lightning-fast dodge burst!",
     "cooldown": 300, "icon_color": (255, 200, 80)},
]

# Round enemies (unkillable!)
ROUND_ENEMIES = [
    {"name": "BUTTER", "color": (255, 220, 80), "desc": "Slippery and deadly!",
     "speed": 2.2, "fire_rate": 70, "proj_speed": 4.5, "proj_color": (255, 230, 100),
     "size": 30, "proj_size": 8, "ability_cooldown": 360,
     "ability_name": "BUTTER BOMB", "ability_desc": "Creates huge slippery zones!"},
    {"name": "SALT", "color": (230, 230, 240), "desc": "Showers you with crystals!",
     "speed": 3.0, "fire_rate": 25, "proj_speed": 5.5, "proj_color": (240, 240, 255),
     "size": 25, "proj_size": 5, "ability_cooldown": 300,
     "ability_name": "SALT RING", "ability_desc": "Traps kernels in closing rings!"},
    {"name": "FIRE", "color": (255, 80, 20), "desc": "Burns everything in its path!",
     "speed": 2.8, "fire_rate": 40, "proj_speed": 6.0, "proj_color": (255, 120, 30),
     "size": 35, "proj_size": 10, "ability_cooldown": 420,
     "ability_name": "INFERNO", "ability_desc": "Charges up a massive fire blast!"},
    {"name": "MICROWAVE", "color": (150, 255, 150), "desc": "Radiation waves everywhere!",
     "speed": 1.5, "fire_rate": 90, "proj_speed": 3.0, "proj_color": (100, 255, 100),
     "size": 45, "proj_size": 15, "ability_cooldown": 480,
     "ability_name": "MAGNETIZE", "ability_desc": "Pulls all kernels toward it!"},
]

AI_NAMES = [
    "Kernel Keith", "Poppy", "Corny", "Butterbean", "Crispy",
    "Salty Sam", "Hot Shot", "Puff", "Crackle", "Snap",
    "Kernel Panic", "Goldie", "Sunny", "Blaze", "Frosty",
    "Smokey", "Sparky", "Nugget", "Biscuit", "Crunchy",
]


# ============================================================
# MUSIC GENERATOR - INTENSE BATTLE MUSIC!
# ============================================================
class MusicGenerator:
    def __init__(self):
        self.sample_rate = 44100

    def generate_wave(self, freq, duration, volume=0.2, wave_type="square"):
        num_samples = int(self.sample_rate * duration)
        buf = bytearray(num_samples * 4)
        period = self.sample_rate / freq if freq > 0 else self.sample_rate
        for i in range(num_samples):
            t = i / self.sample_rate
            if wave_type == "square":
                val = int(32767 * volume) if (i % int(period)) < (period / 2) else int(-32767 * volume)
            elif wave_type == "saw":
                val = int(32767 * volume * (2 * (i % int(period)) / period - 1))
            elif wave_type == "triangle":
                phase = (i % int(period)) / period
                val = int(32767 * volume * (4 * abs(phase - 0.5) - 1))
            elif wave_type == "noise":
                val = int(32767 * volume * (random.random() * 2 - 1))
            elif wave_type == "pulse25":
                val = int(32767 * volume) if (i % int(period)) < (period * 0.25) else int(-32767 * volume * 0.3)
            else:  # sine
                val = int(32767 * volume * math.sin(2 * math.pi * freq * i / self.sample_rate))
            # Apply envelope (attack/decay)
            if i < 200:
                val = int(val * i / 200)  # quick attack
            elif i > num_samples - 400:
                val = int(val * (num_samples - i) / 400)  # release
            lo = val & 0xFF
            hi = (val >> 8) & 0xFF
            buf[i*4] = lo
            buf[i*4+1] = hi
            buf[i*4+2] = lo
            buf[i*4+3] = hi
        return pygame.mixer.Sound(buffer=bytes(buf))

    def _mix_layers(self, layers):
        """Mix multiple note sequences into one sound buffer."""
        # Each layer: list of (Sound, start_time_seconds)
        if not layers:
            return pygame.mixer.Sound(buffer=bytes(4))
        # Find total duration
        max_end = 0
        for sound, start in layers:
            max_end = max(max_end, start + sound.get_length())
        total_samples = int(max_end * self.sample_rate)
        buf = bytearray(total_samples * 4)

        for sound, start in layers:
            raw = sound.get_raw()
            offset = int(start * self.sample_rate) * 4
            for j in range(len(raw)):
                idx = offset + j
                if idx >= len(buf):
                    break
                # Proper mixing: signed addition with clamping
                existing = buf[idx]
                new_val = raw[j]
                mixed = existing + new_val
                buf[idx] = min(255, mixed)

        return pygame.mixer.Sound(buffer=bytes(buf))

    def generate_battle_music(self):
        """INTENSE multi-layered battle music — drums, bass, lead, arpeggios!"""
        bpm = 175
        beat = 60.0 / bpm
        layers = []
        time_pos = 0

        # === DRUM TRACK (driving 4-on-the-floor with fills) ===
        kick_pattern = [1,0,0,0, 1,0,0,0, 1,0,0,0, 1,0,1,0,
                        1,0,0,0, 1,0,0,0, 1,0,0,0, 1,1,0,1]
        hat_pattern =  [1,1,1,1, 1,1,1,1, 1,1,1,1, 1,1,1,1,
                        1,1,1,1, 1,1,1,1, 1,0,1,1, 1,1,1,1]
        snare_pattern =[0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,0,0,
                        0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,0,1]

        for i, k in enumerate(kick_pattern):
            t = i * beat * 0.25
            if k:
                layers.append((self.generate_wave(55, beat*0.2, 0.28, "square"), t))
            if i < len(hat_pattern) and hat_pattern[i]:
                layers.append((self.generate_wave(random.randint(800, 1200), beat*0.05, 0.08, "noise"), t))
            if i < len(snare_pattern) and snare_pattern[i]:
                layers.append((self.generate_wave(200, beat*0.1, 0.18, "noise"), t))

        # === BASS LINE (aggressive saw-wave with movement) ===
        bass_notes = [
            (110, 2), (110, 1), (82, 1), (110, 1), (138, 1), (110, 1), (82, 1),
            (110, 2), (146, 1), (138, 1), (110, 1), (82, 1), (73, 1), (82, 1),
        ]
        bass_t = 0
        for freq, beats in bass_notes:
            dur = beats * beat * 0.9
            layers.append((self.generate_wave(freq, dur, 0.20, "saw"), bass_t))
            bass_t += beats * beat

        # === LEAD MELODY (pulse wave — retro & catchy) ===
        lead_notes = [
            (440, 1), (523, 0.5), (587, 0.5), (659, 1), (587, 0.5), (523, 0.5),
            (440, 1), (392, 0.5), (440, 0.5), (523, 2),
            (587, 1), (659, 0.5), (784, 0.5), (659, 1), (587, 0.5), (523, 0.5),
            (440, 1), (523, 0.5), (440, 0.5), (392, 2),
        ]
        lead_t = 0
        for freq, beats in lead_notes:
            dur = beats * beat * 0.85
            layers.append((self.generate_wave(freq, dur, 0.14, "pulse25"), lead_t))
            lead_t += beats * beat

        # === ARPEGGIOS (fast triangles for energy) ===
        arp_notes = [220, 277, 330, 440, 330, 277, 220, 165,
                     220, 330, 392, 440, 523, 440, 392, 330]
        arp_t = 0
        for note in arp_notes:
            layers.append((self.generate_wave(note, beat*0.2, 0.08, "triangle"), arp_t))
            arp_t += beat * 0.25

        # === POWER CHORD STABS (every 4 beats) ===
        chord_times = [0, 4*beat, 8*beat, 12*beat]
        for ct in chord_times:
            layers.append((self.generate_wave(110, beat*0.15, 0.12, "saw"), ct))
            layers.append((self.generate_wave(138, beat*0.15, 0.10, "saw"), ct))
            layers.append((self.generate_wave(165, beat*0.15, 0.08, "saw"), ct))

        return self._mix_layers(layers)

    def generate_menu_music(self):
        """Chill menu theme — ambient pads with gentle melody."""
        bpm = 90
        beat = 60.0 / bpm
        layers = []

        # Pad chords (soft sine waves)
        pad_chords = [(262, 392, 523), (294, 440, 587), (330, 494, 659), (262, 392, 523)]
        pad_t = 0
        for chord in pad_chords:
            for freq in chord:
                layers.append((self.generate_wave(freq, beat*3.5, 0.06, "sine"), pad_t))
            pad_t += beat * 4

        # Gentle melody
        melody = [(523, 1), (587, 1), (659, 2), (587, 1), (523, 1), (494, 2),
                  (440, 1), (523, 1), (587, 2), (523, 1), (494, 1), (440, 2)]
        mel_t = beat * 2
        for freq, beats in melody:
            layers.append((self.generate_wave(freq, beats*beat*0.8, 0.09, "triangle"), mel_t))
            mel_t += beats * beat

        return self._mix_layers(layers)

    def generate_victory_music(self):
        """Triumphant victory fanfare!"""
        bpm = 150
        beat = 60.0 / bpm
        layers = []

        # Fanfare melody (bold square wave)
        fanfare = [(523, 0.5), (523, 0.25), (523, 0.25), (659, 0.5), (784, 0.5),
                   (1047, 1.5), (784, 0.5), (1047, 2)]
        t = 0
        for freq, beats in fanfare:
            layers.append((self.generate_wave(freq, beats*beat*0.9, 0.16, "square"), t))
            t += beats * beat

        # Harmony (thirds below)
        harmony = [(392, 0.5), (392, 0.25), (392, 0.25), (523, 0.5), (587, 0.5),
                   (784, 1.5), (587, 0.5), (784, 2)]
        t = 0
        for freq, beats in harmony:
            layers.append((self.generate_wave(freq, beats*beat*0.9, 0.10, "triangle"), t))
            t += beats * beat

        # Bass hits
        bass_hits = [(131, 0), (165, beat*2), (196, beat*4)]
        for freq, start in bass_hits:
            layers.append((self.generate_wave(freq, beat*1.5, 0.18, "saw"), start))

        # Cymbal crash
        layers.append((self.generate_wave(900, beat*2, 0.06, "noise"), 0))

        return self._mix_layers(layers)

    def generate_danger_music(self):
        """Tense music for when few kernels remain."""
        bpm = 200
        beat = 60.0 / bpm
        layers = []

        # Fast heartbeat bass
        for i in range(16):
            t = i * beat
            layers.append((self.generate_wave(60, beat*0.15, 0.25, "square"), t))
            layers.append((self.generate_wave(60, beat*0.1, 0.20, "square"), t + beat*0.5))

        # Tense high stabs
        stab_notes = [440, 466, 440, 466, 523, 466, 440, 392]
        for i, note in enumerate(stab_notes):
            layers.append((self.generate_wave(note, beat*0.3, 0.12, "pulse25"), i*beat*2))

        # Alarm-like rising arp
        for i in range(8):
            freq = 300 + i * 50
            layers.append((self.generate_wave(freq, beat*0.15, 0.08, "square"), i*beat*0.5))

        return self._mix_layers(layers)

    def play_loop(self, sound):
        channel = sound.play(loops=-1)
        return sound

    def play_once(self, sound):
        sound.play()
        return sound


# ============================================================
# PROJECTILE
# ============================================================
class Projectile:
    def __init__(self, x, y, dx, dy, speed, color, size, from_enemy_type=""):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.speed = speed
        self.color = color
        self.size = size
        self.from_enemy_type = from_enemy_type
        self.life = 600  # 10 seconds max
        self.trail = []

    def update(self):
        self.trail.append((self.x, self.y))
        if len(self.trail) > 8:
            self.trail.pop(0)
        self.x += self.dx * self.speed
        self.y += self.dy * self.speed
        self.life -= 1

    def draw(self, surface):
        # Special butter bomb drawing
        if getattr(self, 'is_bomb', False):
            x, y = int(self.x), int(self.y)
            s = self.size
            # Big wobbling butter glob
            wobble = math.sin(self.life * 0.2) * 3
            # Shadow
            shadow_surf = pygame.Surface((s*2+8, 10), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow_surf, (0, 0, 0, 40), (0, 0, s*2+8, 10))
            surface.blit(shadow_surf, (x - s - 4, y + s + 2))
            # Outer glow
            glow_r = s + 10
            glow_surf = pygame.Surface((glow_r*2+4, glow_r*2+4), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (255, 200, 0, 50), (glow_r+2, glow_r+2), glow_r)
            surface.blit(glow_surf, (x - glow_r - 2, y - glow_r - 2))
            # Main body (round butter glob)
            pygame.draw.circle(surface, (255, 210, 40), (x, y), s + int(wobble))
            pygame.draw.circle(surface, (255, 240, 100), (x, y), s - 4 + int(wobble))
            # Shiny highlight
            pygame.draw.circle(surface, (255, 255, 200), (x - s//3, y - s//3), 4)
            pygame.draw.circle(surface, (255, 255, 255), (x - s//3, y - s//3), 2)
            # "BOMB" text above
            font = pygame.font.Font(None, 16)
            bomb_text = font.render("BOMB!", True, (255, 80, 80))
            surface.blit(bomb_text, (x - bomb_text.get_width()//2, y - s - 14))
            # Drip trail
            for i, (tx, ty) in enumerate(self.trail):
                drip_r = max(2, int(6 * (i+1) / len(self.trail))) if self.trail else 2
                pygame.draw.circle(surface, (255, 220, 60), (int(tx), int(ty)), drip_r)
            return

        # Trail with sparkles
        for i, (tx, ty) in enumerate(self.trail):
            alpha = (i + 1) / len(self.trail)
            r = max(1, int(self.size * alpha * 0.7))
            trail_color = tuple(min(255, int(c * alpha * 0.6)) for c in self.color)
            pygame.draw.circle(surface, trail_color, (int(tx), int(ty)), r)
            # Tiny sparkle dots along trail
            if i % 2 == 0:
                spark_off_x = random.randint(-3, 3)
                spark_off_y = random.randint(-3, 3)
                pygame.draw.circle(surface, (255, 255, 220), (int(tx) + spark_off_x, int(ty) + spark_off_y), 1)

        # Outer glow (pulsating)
        pulse = abs(math.sin(self.life * 0.15)) * 0.4 + 0.6
        glow_r = int(self.size * 2 * pulse)
        glow_surf = pygame.Surface((glow_r*2+4, glow_r*2+4), pygame.SRCALPHA)
        glow_alpha = int(40 * pulse)
        pygame.draw.circle(glow_surf, (*self.color[:3], glow_alpha), (glow_r+2, glow_r+2), glow_r)
        surface.blit(glow_surf, (int(self.x) - glow_r - 2, int(self.y) - glow_r - 2))

        # Main projectile
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.size)
        # Inner bright core
        core_color = tuple(min(255, c + 80) for c in self.color)
        pygame.draw.circle(surface, core_color, (int(self.x), int(self.y)), max(1, self.size - 2))
        # White hot center
        pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), max(1, self.size - 3))


# ============================================================
# KERNEL (Player or AI)
# ============================================================
class Kernel:
    def __init__(self, x, y, name, kernel_type, is_player=False):
        self.x = x
        self.y = y
        self.name = name
        self.kernel_type = kernel_type  # 0=Shield, 1=Heal, 2=Dash
        self.is_player = is_player
        self.alive = True
        self.hp = 3  # 3 hits to pop
        self.max_hp = 3
        self.speed = 3.0 if is_player else 2.0 + random.random() * 1.0
        self.size = 14
        self.direction = random.random() * math.pi * 2
        self.anim_frame = 0
        self.pop_frame = 0  # for death animation
        self.popping = False

        # Ability state
        self.ability_cooldown = 0
        self.ability_active = False
        self.ability_timer = 0

        # Shield specific
        self.shield_active = False
        self.shield_hp = 0
        self.shield_pop_frame = 0  # shield break animation

        # Heal specific
        self.heal_absorb = False
        self.heal_particles = []  # rising + symbols

        # Dash specific
        self.dashing = False
        self.dash_timer = 0
        self.dash_dx = 0
        self.dash_dy = 0
        self.dash_trail = []

        # Hit flash (white flash on damage)
        self.hit_flash = 0
        self.flinch_dx = 0
        self.flinch_dy = 0
        self.flinch_timer = 0

        # Movement tracking for squash-and-stretch
        self.prev_x = x
        self.prev_y = y
        self.move_speed_sq = 0

        # AI behavior
        self.ai_target_x = x
        self.ai_target_y = y
        self.ai_dodge_timer = 0
        self.ai_ability_chance = 0.008

        # Color based on type
        self.base_color = KERNEL_TYPES[kernel_type]["color"] if not is_player else None
        if is_player:
            self.base_color = KERNEL_TYPES[kernel_type]["color"]

        # Unique tint for AI
        if not is_player:
            tint = random.randint(-30, 30)
            r = max(0, min(255, self.base_color[0] + tint))
            g = max(0, min(255, self.base_color[1] + tint))
            b = max(0, min(255, self.base_color[2] + tint))
            self.base_color = (r, g, b)

    def use_ability(self):
        if self.ability_cooldown > 0 or not self.alive:
            return False
        kt = KERNEL_TYPES[self.kernel_type]
        self.ability_cooldown = kt["cooldown"]

        if self.kernel_type == 0:  # Shield
            self.shield_active = True
            self.shield_hp = 1
            self.ability_timer = 300  # 5 seconds
        elif self.kernel_type == 1:  # Heal
            self.heal_absorb = True
            self.ability_timer = 180  # 3 seconds
        elif self.kernel_type == 2:  # Dash
            self.dashing = True
            self.dash_timer = 15  # quick burst
            self.dash_dx = math.cos(self.direction)
            self.dash_dy = math.sin(self.direction)
        return True

    def take_hit(self, proj_dx=0, proj_dy=0):
        if self.dashing:
            return False  # invulnerable during dash

        if self.shield_active and self.shield_hp > 0:
            self.shield_hp -= 1
            if self.shield_hp <= 0:
                self.shield_active = False
                self.shield_pop_frame = 15  # Shield break effect!
            return False  # blocked!

        if self.heal_absorb:
            self.hp = min(self.max_hp, self.hp + 1)
            self.heal_absorb = False
            # Green heal burst
            for i in range(5):
                self.heal_particles.append({
                    "x": self.x + random.randint(-8, 8),
                    "y": self.y,
                    "vy": -random.uniform(0.5, 2.0),
                    "life": 30 + random.randint(0, 15),
                    "char": "+"
                })
            return False  # healed instead!

        self.hp -= 1
        self.hit_flash = 10  # White flash for 10 frames
        # Flinch: knockback in projectile direction
        self.flinch_dx = proj_dx * 4
        self.flinch_dy = proj_dy * 4
        self.flinch_timer = 8
        if self.hp <= 0:
            self.popping = True
            self.pop_frame = 0
            return True  # popped!
        return False

    def update(self, arena_rect, projectiles, enemy_x, enemy_y, all_kernels):
        if not self.alive:
            if self.popping:
                self.pop_frame += 1
                if self.pop_frame > 45:  # Longer pop animation
                    self.popping = False
            return

        self.anim_frame += 1

        # Track movement for squash-and-stretch
        dx = self.x - self.prev_x
        dy = self.y - self.prev_y
        self.move_speed_sq = dx * dx + dy * dy
        self.prev_x = self.x
        self.prev_y = self.y

        # Hit flash decay
        if self.hit_flash > 0:
            self.hit_flash -= 1

        # Shield break animation
        if self.shield_pop_frame > 0:
            self.shield_pop_frame -= 1

        # Flinch movement
        if self.flinch_timer > 0:
            self.x += self.flinch_dx * (self.flinch_timer / 8)
            self.y += self.flinch_dy * (self.flinch_timer / 8)
            self.flinch_timer -= 1

        # Heal particles update
        for hp in self.heal_particles[:]:
            hp["y"] += hp["vy"]
            hp["life"] -= 1
            if hp["life"] <= 0:
                self.heal_particles.remove(hp)

        # Cooldowns
        if self.ability_cooldown > 0:
            self.ability_cooldown -= 1
        if self.ability_timer > 0:
            self.ability_timer -= 1
            if self.ability_timer <= 0:
                self.shield_active = False
                self.heal_absorb = False

        # Dash movement
        if self.dashing:
            self.dash_trail.append((self.x, self.y, self.base_color))
            if len(self.dash_trail) > 12:
                self.dash_trail.pop(0)
            self.x += self.dash_dx * 12
            self.y += self.dash_dy * 12
            self.dash_timer -= 1
            if self.dash_timer <= 0:
                self.dashing = False
                self.dash_trail = []
        elif not self.is_player:
            # AI movement
            self.ai_update(arena_rect, projectiles, enemy_x, enemy_y, all_kernels)

        # Keep in arena
        margin = self.size + 5
        self.x = max(arena_rect[0] + margin, min(arena_rect[0] + arena_rect[2] - margin, self.x))
        self.y = max(arena_rect[1] + margin, min(arena_rect[1] + arena_rect[3] - margin, self.y))

    def ai_update(self, arena_rect, projectiles, enemy_x, enemy_y, all_kernels):
        # Dodge projectiles (high priority)
        closest_proj = None
        closest_dist = 150
        for p in projectiles:
            d = math.sqrt((p.x - self.x)**2 + (p.y - self.y)**2)
            if d < closest_dist:
                closest_dist = d
                closest_proj = p

        if closest_proj and closest_dist < 100:
            # Dodge perpendicular to projectile direction
            dodge_angle = math.atan2(closest_proj.dy, closest_proj.dx) + math.pi/2
            if random.random() < 0.5:
                dodge_angle += math.pi
            self.x += math.cos(dodge_angle) * self.speed * 1.5
            self.y += math.sin(dodge_angle) * self.speed * 1.5
            self.direction = dodge_angle

            # Use ability when in danger
            if closest_dist < 60 and self.ability_cooldown <= 0:
                self.use_ability()
        else:
            # Stay away from enemy
            dist_to_enemy = math.sqrt((enemy_x - self.x)**2 + (enemy_y - self.y)**2)
            if dist_to_enemy < 180:
                flee_angle = math.atan2(self.y - enemy_y, self.x - enemy_x)
                self.x += math.cos(flee_angle) * self.speed
                self.y += math.sin(flee_angle) * self.speed
                self.direction = flee_angle
            else:
                # Wander
                self.ai_dodge_timer -= 1
                if self.ai_dodge_timer <= 0:
                    self.ai_dodge_timer = random.randint(30, 90)
                    self.ai_target_x = random.randint(arena_rect[0] + 50, arena_rect[0] + arena_rect[2] - 50)
                    self.ai_target_y = random.randint(arena_rect[1] + 50, arena_rect[1] + arena_rect[3] - 50)

                dx = self.ai_target_x - self.x
                dy = self.ai_target_y - self.y
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > 5:
                    self.x += (dx / dist) * self.speed * 0.7
                    self.y += (dy / dist) * self.speed * 0.7
                    self.direction = math.atan2(dy, dx)

        # Random ability use
        if random.random() < self.ai_ability_chance and self.ability_cooldown <= 0:
            self.use_ability()

    def draw(self, surface, frame):
        if self.popping:
            # === EPIC POP EXPLOSION ===
            progress = self.pop_frame / 45.0

            # Phase 1: White flash (first 5 frames)
            if self.pop_frame < 5:
                flash_r = self.size + 20
                flash_surf = pygame.Surface((flash_r*2, flash_r*2), pygame.SRCALPHA)
                flash_alpha = int(255 * (1 - self.pop_frame / 5.0))
                pygame.draw.circle(flash_surf, (255, 255, 255, flash_alpha), (flash_r, flash_r), flash_r)
                surface.blit(flash_surf, (int(self.x) - flash_r, int(self.y) - flash_r))

            # Phase 2: Expanding debris ring
            for i in range(16):
                angle = i * math.pi / 8 + self.pop_frame * 0.12
                dist = progress * 55
                spin = math.sin(self.pop_frame * 0.3 + i * 0.5) * 3
                px = self.x + math.cos(angle) * dist + spin
                py = self.y + math.sin(angle) * dist
                size = max(1, int(6 * (1 - progress)))
                alpha = max(0, int(255 * (1 - progress)))
                # Alternating white and yellow chunks
                if i % 2 == 0:
                    col = (alpha, alpha, min(255, alpha + 50))
                else:
                    col = (min(255, alpha + 30), alpha, max(0, alpha - 80))
                pygame.draw.circle(surface, col, (int(px), int(py)), size)
                # Trailing sparks from each chunk
                if progress < 0.6:
                    spark_x = px - math.cos(angle) * 5
                    spark_y = py - math.sin(angle) * 5
                    pygame.draw.circle(surface, (255, 255, 200), (int(spark_x), int(spark_y)), 1)

            # Phase 3: Expanding shockwave ring
            if self.pop_frame < 25:
                ring_r = int(self.pop_frame * 3)
                ring_alpha = max(0, 180 - self.pop_frame * 8)
                ring_surf = pygame.Surface((ring_r*2+4, ring_r*2+4), pygame.SRCALPHA)
                pygame.draw.circle(ring_surf, (*self.base_color[:3], ring_alpha), (ring_r+2, ring_r+2), ring_r, 3)
                surface.blit(ring_surf, (int(self.x) - ring_r - 2, int(self.y) - ring_r - 2))

            # "POP!" text with bounce
            if self.pop_frame < 25:
                scale = 1.0 + max(0, 1.0 - self.pop_frame / 8.0) * 0.8
                font = pygame.font.Font(None, int(32 * scale))
                pop_text = font.render("POP!", True, (255, 255, 100))
                text_y = int(self.y) - 30 - self.pop_frame * 1.5
                surface.blit(pop_text, (int(self.x) - pop_text.get_width()//2, int(text_y)))

            # Smoke puffs (later frames)
            if 10 < self.pop_frame < 35:
                for i in range(3):
                    smoke_angle = random.uniform(0, math.pi * 2)
                    smoke_dist = random.uniform(5, progress * 30)
                    sx = self.x + math.cos(smoke_angle) * smoke_dist
                    sy = self.y + math.sin(smoke_angle) * smoke_dist
                    smoke_r = random.randint(3, 7)
                    smoke_alpha = max(0, 60 - self.pop_frame)
                    smoke_surf = pygame.Surface((smoke_r*2+2, smoke_r*2+2), pygame.SRCALPHA)
                    pygame.draw.circle(smoke_surf, (180, 180, 180, smoke_alpha), (smoke_r+1, smoke_r+1), smoke_r)
                    surface.blit(smoke_surf, (int(sx) - smoke_r - 1, int(sy) - smoke_r - 1))
            return

        if not self.alive:
            return

        # === DASH TRAIL with color fade ===
        for i, trail_data in enumerate(self.dash_trail):
            tx, ty = trail_data[0], trail_data[1]
            t_col = trail_data[2] if len(trail_data) > 2 else self.base_color
            alpha = (i + 1) / max(1, len(self.dash_trail))
            r = max(1, int(self.size * alpha * 0.8))
            # Ghostly afterimage
            ghost_surf = pygame.Surface((r*2+2, r*2+2), pygame.SRCALPHA)
            ghost_alpha = int(120 * alpha)
            ghost_col = (*t_col[:3], ghost_alpha)
            pygame.draw.circle(ghost_surf, ghost_col, (r+1, r+1), r)
            surface.blit(ghost_surf, (int(tx) - r - 1, int(ty) - r - 1))
            # Speed lines behind dash
            if i > 0:
                prev = self.dash_trail[i-1]
                pygame.draw.line(surface, (255, 255, 200, 80) if len(self.dash_trail) > 2 else (255, 255, 200),
                               (int(prev[0]), int(prev[1])), (int(tx), int(ty)), 1)

        x, y = int(self.x), int(self.y)
        s = self.size

        # === SQUASH AND STRETCH based on movement speed ===
        move_spd = math.sqrt(self.move_speed_sq) if self.move_speed_sq > 0 else 0
        stretch_factor = min(3.0, move_spd * 0.3)
        base_wobble = math.sin(self.anim_frame * 0.08) * 1.5
        if self.dashing:
            stretch_factor = 4.0  # Maximum stretch during dash
        stretch_x = s + int(base_wobble) - int(stretch_factor * 0.3)
        stretch_y = s - int(base_wobble) + int(stretch_factor * 0.5)

        # Flinch wobble
        if self.flinch_timer > 0:
            flinch_wobble = math.sin(self.flinch_timer * 2) * 3
            stretch_x += int(flinch_wobble)

        # === SHADOW (slightly bouncing) ===
        shadow_bounce = abs(math.sin(self.anim_frame * 0.06)) * 2
        shadow_surf = pygame.Surface((stretch_x*2+6, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 50), (0, 0, stretch_x*2+6, 8))
        surface.blit(shadow_surf, (x - stretch_x - 3, y + stretch_y + 2 + int(shadow_bounce)))

        # === KERNEL BODY (distinct shapes per type!) ===
        body_color = self.base_color
        if self.dashing:
            body_color = (255, 255, 200)
        if self.hit_flash > 0:
            flash_mix = self.hit_flash / 10.0
            body_color = (
                int(body_color[0] + (255 - body_color[0]) * flash_mix),
                int(body_color[1] + (255 - body_color[1]) * flash_mix),
                int(body_color[2] + (255 - body_color[2]) * flash_mix)
            )

        # --- TYPE-SPECIFIC BODY SHAPES ---
        if self.kernel_type == 0:  # SHIELD — round, chunky, armored look
            # Main round body
            pygame.draw.circle(surface, body_color, (x, y), stretch_x)
            # Armor plate highlight
            highlight = tuple(min(255, c + 50) for c in body_color)
            pygame.draw.circle(surface, highlight, (x, y), stretch_x - 3)
            # Armor lines (like hexagonal plates)
            darker = tuple(max(0, c - 40) for c in body_color)
            pygame.draw.arc(surface, darker, (x-s+2, y-s+2, s*2-4, s*2-4), 0, math.pi*0.6, 2)
            pygame.draw.arc(surface, darker, (x-s+2, y-s+2, s*2-4, s*2-4), math.pi, math.pi*1.6, 2)
            # Shield emblem (tiny shield icon on body)
            emblem_y = y + 2
            pygame.draw.polygon(surface, (200, 230, 255),
                [(x, emblem_y - 4), (x + 4, emblem_y - 2), (x + 3, emblem_y + 3),
                 (x, emblem_y + 5), (x - 3, emblem_y + 3), (x - 4, emblem_y - 2)])
            # Specular
            pygame.draw.circle(surface, (255, 255, 255), (x - s//3, y - s//3), 2)

        elif self.kernel_type == 1:  # HEAL — soft, bean-shaped, green cross marking
            # Bean body (two overlapping ellipses for organic shape)
            pygame.draw.ellipse(surface, body_color,
                (x - stretch_x, y - stretch_y + 1, stretch_x*2, stretch_y*2 - 2))
            # Upper bump (makes it look like a seed)
            pygame.draw.ellipse(surface, body_color,
                (x - stretch_x + 2, y - stretch_y - 2, stretch_x*2 - 4, stretch_y + 4))
            # Highlight
            highlight = tuple(min(255, c + 50) for c in body_color)
            pygame.draw.ellipse(surface, highlight,
                (x - stretch_x + 4, y - stretch_y + 3, stretch_x*2 - 10, stretch_y*2 - 10))
            # Green cross emblem
            cross_y = y + 1
            pygame.draw.rect(surface, (200, 255, 200), (x - 2, cross_y - 4, 4, 8))
            pygame.draw.rect(surface, (200, 255, 200), (x - 4, cross_y - 2, 8, 4))
            # Soft glow
            pygame.draw.circle(surface, (255, 255, 255), (x - s//4, y - s//3), 2)

        elif self.kernel_type == 2:  # DASH — sleek, pointed, aerodynamic
            # Teardrop/bullet shape pointing in direction of movement
            move_angle = self.direction
            # Elongated body
            pts = []
            for i in range(8):
                a = i * math.pi * 2 / 8
                # Stretch forward in move direction
                r = stretch_x * 0.9
                if abs(a - move_angle) < 0.8 or abs(a - move_angle + math.pi*2) < 0.8:
                    r = stretch_x * 1.3  # Pointed nose
                elif abs(a - move_angle - math.pi) < 0.8 or abs(a - move_angle + math.pi) < 0.8:
                    r = stretch_x * 0.7  # Tapered tail
                pts.append((x + int(math.cos(a) * r), y + int(math.sin(a) * r)))
            pygame.draw.polygon(surface, body_color, pts)
            # Speed stripe
            highlight = tuple(min(255, c + 60) for c in body_color)
            stripe_dx = math.cos(move_angle) * s * 0.4
            stripe_dy = math.sin(move_angle) * s * 0.4
            pygame.draw.line(surface, highlight,
                (int(x - stripe_dx), int(y - stripe_dy)),
                (int(x + stripe_dx), int(y + stripe_dy)), 2)
            # Lightning bolt emblem
            bolt_x, bolt_y = x, y + 2
            pygame.draw.polygon(surface, (255, 255, 150),
                [(bolt_x-1, bolt_y-5), (bolt_x+3, bolt_y-1), (bolt_x, bolt_y),
                 (bolt_x+2, bolt_y+5), (bolt_x-3, bolt_y+1), (bolt_x, bolt_y)])
            # Specular
            pygame.draw.circle(surface, (255, 255, 255), (x - s//4, y - s//4), 2)

        # === TINY ARMS (animated! wave when idle, pump when moving) ===
        arm_swing = math.sin(self.anim_frame * 0.12) * 15  # degrees
        if move_spd > 2:
            arm_swing = math.sin(self.anim_frame * 0.3) * 25  # faster pump when running

        # Left arm
        arm_angle_l = math.pi * 0.7 + math.radians(arm_swing)
        arm_x1 = x + int(math.cos(arm_angle_l) * (stretch_x - 2))
        arm_y1 = y + int(math.sin(arm_angle_l) * (stretch_y - 2))
        arm_x2 = arm_x1 + int(math.cos(arm_angle_l + 0.3) * 6)
        arm_y2 = arm_y1 + int(math.sin(arm_angle_l + 0.3) * 6)
        pygame.draw.line(surface, tuple(max(0, c - 30) for c in body_color), (arm_x1, arm_y1), (arm_x2, arm_y2), 2)
        # Tiny hand
        pygame.draw.circle(surface, tuple(min(255, c + 20) for c in body_color), (arm_x2, arm_y2), 2)

        # Right arm
        arm_angle_r = math.pi * 0.3 - math.radians(arm_swing)
        arm_x1 = x + int(math.cos(arm_angle_r) * (stretch_x - 2))
        arm_y1 = y + int(math.sin(arm_angle_r) * (stretch_y - 2))
        arm_x2 = arm_x1 + int(math.cos(arm_angle_r - 0.3) * 6)
        arm_y2 = arm_y1 + int(math.sin(arm_angle_r - 0.3) * 6)
        pygame.draw.line(surface, tuple(max(0, c - 30) for c in body_color), (arm_x1, arm_y1), (arm_x2, arm_y2), 2)
        pygame.draw.circle(surface, tuple(min(255, c + 20) for c in body_color), (arm_x2, arm_y2), 2)

        # === TINY FEET (animated waddle) ===
        foot_bob = math.sin(self.anim_frame * 0.15) * 2
        foot_color = tuple(max(0, c - 50) for c in body_color)
        # Left foot
        pygame.draw.ellipse(surface, foot_color,
            (x - 6, y + stretch_y - 2 + int(foot_bob), 5, 4))
        # Right foot
        pygame.draw.ellipse(surface, foot_color,
            (x + 1, y + stretch_y - 2 - int(foot_bob), 5, 4))

        # === EYES (expressive, looking around) ===
        eye_y = y - 3
        eye_sep = 5
        # White sclera
        eye_size = 4
        if self.hp == 1:
            eye_size = 5  # Wide scared eyes
        pygame.draw.circle(surface, (255, 255, 255), (x - eye_sep, eye_y), eye_size)
        pygame.draw.circle(surface, (255, 255, 255), (x + eye_sep, eye_y), eye_size)
        # Pupils (look in direction, dilate when scared)
        look_dx = math.cos(self.direction) * 1.5
        look_dy = math.sin(self.direction) * 1.5
        pupil_size = 2 if self.hp > 1 else 3
        pygame.draw.circle(surface, (30, 30, 30), (int(x - eye_sep + look_dx), int(eye_y + look_dy)), pupil_size)
        pygame.draw.circle(surface, (30, 30, 30), (int(x + eye_sep + look_dx), int(eye_y + look_dy)), pupil_size)
        # Eye shine
        pygame.draw.circle(surface, (255, 255, 255), (int(x - eye_sep + look_dx - 1), int(eye_y + look_dy - 1)), 1)
        pygame.draw.circle(surface, (255, 255, 255), (int(x + eye_sep + look_dx - 1), int(eye_y + look_dy - 1)), 1)

        # Type-specific eye flair
        if self.kernel_type == 0:  # Shield — thick brow ridges
            pygame.draw.line(surface, tuple(max(0, c-60) for c in body_color),
                (x - eye_sep - 3, eye_y - 4), (x - eye_sep + 3, eye_y - 3), 2)
            pygame.draw.line(surface, tuple(max(0, c-60) for c in body_color),
                (x + eye_sep - 3, eye_y - 3), (x + eye_sep + 3, eye_y - 4), 2)
        elif self.kernel_type == 2:  # Dash — determined squint
            if not (self.hp == 1):
                pygame.draw.line(surface, body_color,
                    (x - eye_sep - 2, eye_y - 2), (x - eye_sep + 2, eye_y - 3), 1)
                pygame.draw.line(surface, body_color,
                    (x + eye_sep - 2, eye_y - 3), (x + eye_sep + 2, eye_y - 2), 1)

        # === MOUTH (emotional) ===
        if self.hp == 1:
            # Scared O mouth
            pygame.draw.ellipse(surface, (50, 50, 50), (x - 4, y + 3, 8, 7))
            pygame.draw.ellipse(surface, (80, 30, 30), (x - 3, y + 4, 6, 5))
        elif self.dashing:
            # Determined grit teeth
            pygame.draw.rect(surface, (50, 50, 50), (x - 4, y + 4, 8, 4))
            pygame.draw.line(surface, (200, 200, 200), (x - 3, y + 6), (x + 3, y + 6), 1)
        elif self.hit_flash > 0:
            # Pain — wavy mouth
            for i in range(5):
                py_off = int(math.sin(i + self.anim_frame * 0.5) * 1.5)
                pygame.draw.circle(surface, (50, 50, 50), (x - 4 + i*2, y + 5 + py_off), 1)
        elif self.heal_absorb:
            # Happy open smile (healing!)
            pygame.draw.arc(surface, (50, 50, 50), (x - 5, y + 1, 10, 8), math.pi, 2*math.pi, 2)
            pygame.draw.line(surface, (255, 200, 200), (x - 3, y + 5), (x + 3, y + 5), 1)
        else:
            # Cute smile
            pygame.draw.arc(surface, (50, 50, 50), (x - 4, y + 2, 8, 6), math.pi, 2*math.pi, 1)
            # Blush cheeks (subtle pink dots)
            if self.kernel_type == 1:  # Heal type gets blush
                pygame.draw.circle(surface, (255, 180, 180), (x - 8, y + 2), 2)
                pygame.draw.circle(surface, (255, 180, 180), (x + 8, y + 2), 2)

        # === SHIELD BUBBLE (animated) ===
        if self.shield_active:
            shield_r = s + 8 + int(math.sin(self.anim_frame * 0.1) * 2)
            shield_surf = pygame.Surface((shield_r*2+4, shield_r*2+4), pygame.SRCALPHA)
            # Rotating hex pattern on shield
            pygame.draw.circle(shield_surf, (100, 180, 255, 70), (shield_r+2, shield_r+2), shield_r)
            pygame.draw.circle(shield_surf, (150, 210, 255, 140), (shield_r+2, shield_r+2), shield_r, 2)
            # Hex segments rotating
            for i in range(6):
                a = self.anim_frame * 0.03 + i * math.pi / 3
                hx = shield_r + 2 + int(math.cos(a) * shield_r * 0.7)
                hy = shield_r + 2 + int(math.sin(a) * shield_r * 0.7)
                pygame.draw.circle(shield_surf, (180, 220, 255, 100), (hx, hy), 3)
            surface.blit(shield_surf, (x - shield_r - 2, y - shield_r - 2))
            # Sparkle
            spark_angle = self.anim_frame * 0.15
            spark_x = x + int(math.cos(spark_angle) * (shield_r - 2))
            spark_y = y + int(math.sin(spark_angle) * (shield_r - 2))
            pygame.draw.circle(surface, (220, 240, 255), (spark_x, spark_y), 3)
            pygame.draw.circle(surface, (255, 255, 255), (spark_x, spark_y), 1)

        # Shield break animation
        if self.shield_pop_frame > 0:
            break_r = s + 8 + (15 - self.shield_pop_frame) * 3
            break_alpha = int(self.shield_pop_frame * 15)
            break_surf = pygame.Surface((break_r*2+4, break_r*2+4), pygame.SRCALPHA)
            pygame.draw.circle(break_surf, (100, 180, 255, break_alpha), (break_r+2, break_r+2), break_r, 2)
            surface.blit(break_surf, (x - break_r - 2, y - break_r - 2))
            # Glass shard particles
            for i in range(6):
                shard_a = i * math.pi / 3 + self.shield_pop_frame * 0.2
                shard_d = (15 - self.shield_pop_frame) * 4
                sx = x + int(math.cos(shard_a) * shard_d)
                sy = y + int(math.sin(shard_a) * shard_d)
                pygame.draw.polygon(surface, (150, 210, 255),
                    [(sx, sy-3), (sx+2, sy+1), (sx-2, sy+1)])

        # === HEAL AURA (spiraling green energy) ===
        if self.heal_absorb:
            for i in range(8):
                angle = self.anim_frame * 0.08 + i * math.pi / 4
                orbit_r = s + 8 + math.sin(self.anim_frame * 0.12 + i) * 4
                hx = x + int(math.cos(angle) * orbit_r)
                hy = y + int(math.sin(angle) * orbit_r)
                pygame.draw.circle(surface, (50, 255, 50), (hx, hy), 3)
                # Green sparkle trail
                trail_x = x + int(math.cos(angle - 0.3) * orbit_r)
                trail_y = y + int(math.sin(angle - 0.3) * orbit_r)
                pygame.draw.circle(surface, (100, 255, 100), (trail_x, trail_y), 1)

        # Rising heal + symbols
        for hp in self.heal_particles:
            alpha = max(0, min(255, hp["life"] * 8))
            font = pygame.font.Font(None, 18)
            plus_surf = font.render("+", True, (50, 255, 50))
            surface.blit(plus_surf, (int(hp["x"]) - 4, int(hp["y"]) - 6))

        # === HP BAR (animated, color-coded) ===
        if self.hp < self.max_hp:
            bar_w = 26
            bar_h = 4
            bar_x = x - bar_w // 2
            bar_y = y + s + 6
            pygame.draw.rect(surface, (40, 40, 40), (bar_x - 1, bar_y - 1, bar_w + 2, bar_h + 2))
            fill = int(bar_w * self.hp / self.max_hp)
            hp_color = (80, 220, 80) if self.hp > 1 else (255, 80, 80)
            # Pulsing red when low HP
            if self.hp == 1:
                pulse = abs(math.sin(self.anim_frame * 0.15)) * 40
                hp_color = (min(255, 215 + int(pulse)), 60, 60)
            pygame.draw.rect(surface, hp_color, (bar_x, bar_y, fill, bar_h))
            # Shine on HP bar
            pygame.draw.line(surface, tuple(min(255, c + 40) for c in hp_color),
                           (bar_x, bar_y), (bar_x + fill, bar_y), 1)

        # === NAME TAG ===
        if not self.is_player:
            font = pygame.font.Font(None, 16)
            name_surf = font.render(self.name, True, (200, 200, 200))
            surface.blit(name_surf, (x - name_surf.get_width()//2, y - s - 14))
        else:
            # Player "YOU" with bouncing arrow
            font = pygame.font.Font(None, 20)
            you_surf = font.render("YOU", True, (255, 255, 100))
            surface.blit(you_surf, (x - you_surf.get_width()//2, y - s - 16))
            arrow_y = y - s - 22 + int(math.sin(self.anim_frame * 0.1) * 3)
            # Glowing arrow
            pygame.draw.polygon(surface, (255, 255, 100),
                              [(x, arrow_y + 6), (x - 5, arrow_y), (x + 5, arrow_y)])
            pygame.draw.polygon(surface, (255, 255, 200),
                              [(x, arrow_y + 4), (x - 3, arrow_y + 1), (x + 3, arrow_y + 1)])

        # === ABILITY COOLDOWN RING ===
        if self.ability_cooldown > 0 and self.is_player:
            cd_pct = self.ability_cooldown / KERNEL_TYPES[self.kernel_type]["cooldown"]
            cd_angle = cd_pct * math.pi * 2
            pygame.draw.arc(surface, (100, 100, 100), (x - s - 5, y - s - 5, (s+5)*2, (s+5)*2),
                          -math.pi/2, -math.pi/2 + cd_angle, 2)
            # "READY!" flash when ability comes off cooldown
        elif self.ability_cooldown == 0 and self.is_player and self.anim_frame % 60 < 30:
            font = pygame.font.Font(None, 12)
            ready_surf = font.render("READY!", True, (100, 255, 100))
            surface.blit(ready_surf, (x - ready_surf.get_width()//2, y + s + 12))


# ============================================================
# ROUND ENEMY (Unkillable!)
# ============================================================
class RoundEnemy:
    def __init__(self, enemy_type, arena_rect):
        self.type = enemy_type
        self.x = arena_rect[0] + arena_rect[2] // 2
        self.y = arena_rect[1] + arena_rect[3] // 2
        self.speed = enemy_type["speed"]
        self.fire_rate = enemy_type["fire_rate"]
        self.fire_timer = 0
        self.size = enemy_type["size"]
        self.arena = arena_rect
        self.direction = random.random() * math.pi * 2
        self.target_x = self.x
        self.target_y = self.y
        self.wander_timer = 0
        self.anim_frame = 0
        self.name = enemy_type["name"]
        self.warning_flash = 0

        # === BOSS ABILITIES ===
        self.ability_timer = 0
        self.ability_cooldown = enemy_type.get("ability_cooldown", 300)
        self.ability_active = False
        self.ability_duration = 0

        # Butter: slippery trail zones
        self.butter_trails = []  # list of {x, y, radius, life}

        # Salt: ring trap
        self.salt_rings = []  # list of {x, y, radius, life, closing}

        # Fire: burning trail
        self.fire_trail = []  # list of {x, y, life, radius}

        # Microwave: magnetize pull
        self.magnetize_active = False
        self.magnetize_timer = 0
        self.nuke_charge = 0  # charging up nuke pulse
        self.inferno_pending = False

    def update(self):
        self.anim_frame += 1
        self.fire_timer += 1
        self.ability_timer += 1

        # Wander around arena menacingly
        self.wander_timer -= 1
        if self.wander_timer <= 0:
            self.wander_timer = random.randint(60, 180)
            self.target_x = random.randint(self.arena[0] + 80, self.arena[0] + self.arena[2] - 80)
            self.target_y = random.randint(self.arena[1] + 80, self.arena[1] + self.arena[3] - 80)

        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.sqrt(dx*dx + dy*dy)
        if dist > 5:
            self.x += (dx / dist) * self.speed
            self.y += (dy / dist) * self.speed
            self.direction = math.atan2(dy, dx)

        # === UPDATE ABILITY ZONES ===
        # Butter trails decay
        for bt in self.butter_trails[:]:
            bt["life"] -= 1
            if bt["life"] <= 0:
                self.butter_trails.remove(bt)

        # Fire trail — leave burning patches
        if self.name == "FIRE" and self.anim_frame % 8 == 0:
            self.fire_trail.append({"x": self.x, "y": self.y, "life": 180, "radius": 20})
        for ft in self.fire_trail[:]:
            ft["life"] -= 1
            if ft["life"] <= 0:
                self.fire_trail.remove(ft)

        # Butter — leave slippery patches periodically
        if self.name == "BUTTER" and self.anim_frame % 30 == 0:
            self.butter_trails.append({"x": self.x, "y": self.y, "radius": 35, "life": 300})

        # Salt rings close in
        for sr in self.salt_rings[:]:
            sr["life"] -= 1
            if sr["closing"]:
                sr["radius"] = max(15, sr["radius"] - 0.5)
            if sr["life"] <= 0:
                self.salt_rings.remove(sr)

        # Microwave magnetize timer
        if self.magnetize_active:
            self.magnetize_timer -= 1
            if self.magnetize_timer <= 0:
                self.magnetize_active = False

        # Nuke charge
        if self.nuke_charge > 0:
            self.nuke_charge -= 1
            if self.nuke_charge <= 0:
                self.nuke_charge = 0
                self.inferno_pending = True

    def should_fire(self):
        if self.fire_timer >= self.fire_rate:
            self.fire_timer = 0
            self.warning_flash = 8
            return True
        return False

    def should_use_ability(self):
        """Check if boss should use special ability."""
        if self.ability_timer >= self.ability_cooldown:
            self.ability_timer = 0
            return True
        return False

    def use_ability(self, kernels, game_particles, game_shockwaves):
        """Execute boss special ability! Returns list of new projectiles."""
        projs = []
        alive_kernels = [k for k in kernels if k.alive]
        if not alive_kernels:
            return projs

        if self.name == "BUTTER":
            # BUTTER BOMB — launches a BIG slow projectile at a kernel
            target = random.choice(alive_kernels)
            dx = target.x - self.x
            dy = target.y - self.y
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > 0:
                bomb = Projectile(self.x, self.y, dx/dist, dy/dist,
                    3.5, (255, 200, 0), 18, "BUTTER_BOMB")
                bomb.is_bomb = True
                bomb.bomb_target_x = target.x
                bomb.bomb_target_y = target.y
                bomb.life = 300
                projs.append(bomb)

        elif self.name == "SALT":
            # SALT RING TRAP — encircles a kernel with closing ring of salt
            target = random.choice(alive_kernels)
            self.salt_rings.append({
                "x": target.x, "y": target.y,
                "radius": 80, "life": 240, "closing": True
            })
            # Also creates a burst when the ring appears
            for i in range(8):
                angle = i * math.pi / 4
                px = target.x + math.cos(angle) * 80
                py = target.y + math.sin(angle) * 80
                game_particles.append({
                    "x": px, "y": py, "dx": 0, "dy": -0.5,
                    "life": 30, "color": (230, 230, 255), "size": 3
                })

        elif self.name == "FIRE":
            # INFERNO — charges up then explodes in massive fire ring
            self.nuke_charge = 60  # 1 second charge-up
            self.inferno_pending = False
            # After charge, the game loop releases the burst immediately

        elif self.name == "MICROWAVE":
            # MAGNETIZE — pulls all kernels toward microwave for 3 seconds
            self.magnetize_active = True
            self.magnetize_timer = 180  # 3 seconds
            # Visual pulse
            game_shockwaves.append({
                "x": self.x, "y": self.y,
                "radius": 200, "max_radius": 200,
                "color": (100, 255, 100), "alpha": 100
            })

        return projs

    def release_inferno_blast(self):
        """Release the charged inferno blast as soon as the timer completes."""
        if self.name != "FIRE" or not self.inferno_pending:
            return []
        self.inferno_pending = False
        projs = []
        for i in range(16):
            angle = i * math.pi / 8
            projs.append(Projectile(self.x, self.y, math.cos(angle), math.sin(angle),
                        8.0, (255, 50, 0), 12, "FIRE"))
        return projs

    def create_projectiles(self, kernels):
        """Fire projectiles at alive kernels."""
        projs = []
        alive_kernels = [k for k in kernels if k.alive]
        if not alive_kernels:
            return projs

        et = self.type

        if self.name == "BUTTER":
            # Aimed shot at random kernel
            target = random.choice(alive_kernels)
            dx = target.x - self.x
            dy = target.y - self.y
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > 0:
                projs.append(Projectile(self.x, self.y, dx/dist, dy/dist,
                            et["proj_speed"], et["proj_color"], et["proj_size"], self.name))
        elif self.name == "SALT":
            # Shotgun burst! 5 projectiles in a spread
            target = random.choice(alive_kernels)
            base_angle = math.atan2(target.y - self.y, target.x - self.x)
            for i in range(5):
                angle = base_angle + (i - 2) * 0.15
                projs.append(Projectile(self.x, self.y, math.cos(angle), math.sin(angle),
                            et["proj_speed"], et["proj_color"], et["proj_size"], self.name))
        elif self.name == "FIRE":
            # Normal ring of fire
            for i in range(8):
                angle = i * math.pi / 4 + self.anim_frame * 0.02
                projs.append(Projectile(self.x, self.y, math.cos(angle), math.sin(angle),
                            et["proj_speed"], et["proj_color"], et["proj_size"], self.name))
        elif self.name == "MICROWAVE":
            # Slow expanding wave — 12 projectiles in all directions
            for i in range(12):
                angle = i * math.pi / 6
                projs.append(Projectile(self.x, self.y, math.cos(angle), math.sin(angle),
                            et["proj_speed"], et["proj_color"], et["proj_size"], self.name))

        return projs

    def apply_zone_effects(self, kernels, on_kernel_pop=None):
        """Apply ongoing zone effects to kernels (called each frame)."""
        for kernel in kernels:
            if not kernel.alive:
                continue

            # BUTTER — slow kernels in butter zones
            for bt in self.butter_trails:
                dist = math.sqrt((kernel.x - bt["x"])**2 + (kernel.y - bt["y"])**2)
                if dist < bt["radius"]:
                    # Slow down! Butter is slippery
                    kernel.x += random.uniform(-0.5, 0.5)
                    kernel.y += random.uniform(-0.5, 0.5)

            # SALT RINGS — damage kernels touching the ring edge
            for sr in self.salt_rings:
                dist = math.sqrt((kernel.x - sr["x"])**2 + (kernel.y - sr["y"])**2)
                ring_r = sr["radius"]
                # If kernel is near the ring edge (within 10px), push them inward
                if abs(dist - ring_r) < 12:
                    # Push toward center
                    push_dx = sr["x"] - kernel.x
                    push_dy = sr["y"] - kernel.y
                    push_dist = math.sqrt(push_dx**2 + push_dy**2)
                    if push_dist > 0:
                        kernel.x += (push_dx / push_dist) * 1.5
                        kernel.y += (push_dy / push_dist) * 1.5

            # FIRE — damage kernels in fire trail
            for ft in self.fire_trail:
                dist = math.sqrt((kernel.x - ft["x"])**2 + (kernel.y - ft["y"])**2)
                if dist < ft["radius"] and self.anim_frame % 60 == 0:
                    # Burn damage every second
                    popped = kernel.take_hit(
                        (kernel.x - ft["x"]) / max(1, dist),
                        (kernel.y - ft["y"]) / max(1, dist)
                    )
                    if popped:
                        if on_kernel_pop:
                            on_kernel_pop(kernel, self.name)
                        else:
                            kernel.alive = False
                        break

            if not kernel.alive:
                continue

            # MICROWAVE — magnetize pulls kernels toward microwave
            if self.magnetize_active:
                dist = math.sqrt((kernel.x - self.x)**2 + (kernel.y - self.y)**2)
                if dist > 30:  # Don't pull if already very close
                    pull_strength = 1.5
                    pull_dx = (self.x - kernel.x) / dist * pull_strength
                    pull_dy = (self.y - kernel.y) / dist * pull_strength
                    kernel.x += pull_dx
                    kernel.y += pull_dy

    def draw(self, surface, frame):
        x, y = int(self.x), int(self.y)
        s = self.size

        # Warning flash before firing (bigger, more dramatic)
        if self.warning_flash > 0:
            self.warning_flash -= 1
            glow_r = s + 25 + (8 - self.warning_flash) * 3
            glow_surf = pygame.Surface((glow_r*2, glow_r*2), pygame.SRCALPHA)
            flash_alpha = int(100 * (self.warning_flash / 8.0))
            pygame.draw.circle(glow_surf, (*self.type["color"][:3], flash_alpha), (glow_r, glow_r), glow_r)
            surface.blit(glow_surf, (x - glow_r, y - glow_r))
            # Exclamation marks around
            font = pygame.font.Font(None, 20)
            for i in range(4):
                a = i * math.pi / 2 + self.anim_frame * 0.1
                ex = x + int(math.cos(a) * (s + 30))
                ey = y + int(math.sin(a) * (s + 30))
                warn_s = font.render("!", True, (255, 50, 50))
                surface.blit(warn_s, (ex - 3, ey - 8))

        # Pulsing menacing aura (double-layer)
        pulse = abs(math.sin(self.anim_frame * 0.06)) * 10
        aura_r = s + int(pulse) + 8
        aura_surf = pygame.Surface((aura_r*2+4, aura_r*2+4), pygame.SRCALPHA)
        pygame.draw.circle(aura_surf, (*self.type["color"][:3], 25), (aura_r+2, aura_r+2), aura_r)
        pygame.draw.circle(aura_surf, (*self.type["color"][:3], 15), (aura_r+2, aura_r+2), aura_r + 5)
        surface.blit(aura_surf, (x - aura_r - 2, y - aura_r - 2))

        # Shadow
        shadow_w = s * 2 + 8
        shadow_surf = pygame.Surface((shadow_w, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 35), (0, 0, shadow_w, 10))
        surface.blit(shadow_surf, (x - shadow_w//2, y + s + 5))

        # Draw enemy based on type
        color = self.type["color"]
        if self.name == "BUTTER":
            # Butter pat with wobble
            wobble = math.sin(self.anim_frame * 0.08) * 2
            pygame.draw.rect(surface, color, (x - s + int(wobble), y - s//2, s*2, s), 0, 8)
            pygame.draw.rect(surface, (255, 240, 150), (x - s + 3 + int(wobble), y - s//2 + 3, s*2 - 6, s - 6), 0, 6)
            # Shiny highlight on butter
            pygame.draw.rect(surface, (255, 250, 200), (x - s//2, y - s//2 + 4, s//2, 3), 0, 2)
            # Animated drips (longer, more viscous)
            for i in range(4):
                drip_x = x - s//2 + i * s//3
                drip_len = 5 + int(abs(math.sin(self.anim_frame * 0.05 + i * 1.5)) * 12)
                drip_y = y + s//2
                pygame.draw.ellipse(surface, (255, 220, 80), (drip_x - 3, drip_y, 6, drip_len))
                # Drip drop at bottom
                if drip_len > 10:
                    pygame.draw.circle(surface, (255, 210, 60), (drip_x, drip_y + drip_len), 3)

        elif self.name == "SALT":
            # Salt shaker with shake animation
            shake_x = int(math.sin(self.anim_frame * 0.3) * 2) if self.fire_timer > self.fire_rate - 20 else 0
            pygame.draw.rect(surface, color, (x - s//2 + shake_x, y - s, s, s*2), 0, 5)
            pygame.draw.rect(surface, (210, 210, 220), (x - s//2 + 2 + shake_x, y - s + 2, s - 4, s*2 - 4), 0, 4)
            # Cap
            pygame.draw.rect(surface, (170, 170, 180), (x - s//2 - 2 + shake_x, y - s - 4, s + 4, 8), 0, 3)
            # Holes on top (animated)
            for i in range(4):
                pygame.draw.circle(surface, (120, 120, 130), (x - 5 + i*3 + shake_x, y - s + 5), 2)
            # Salt crystals cascading down
            for i in range(8):
                salt_frame = (self.anim_frame + i * 7) % 40
                px = x + shake_x + random.randint(-s//2, s//2)
                py = y + s + salt_frame * 0.5
                crystal_size = 2 if salt_frame < 20 else 1
                alpha = max(0, 255 - salt_frame * 6)
                if alpha > 0:
                    pygame.draw.rect(surface, (240, 240, 255), (px, int(py), crystal_size, crystal_size))

        elif self.name == "FIRE":
            # Multi-layer animated flame
            # Outer flame (dark red, flickering)
            for layer in range(3):
                flame_pts = []
                num_pts = 12 - layer * 2
                for i in range(num_pts):
                    angle = i * math.pi * 2 / num_pts
                    flicker = math.sin(self.anim_frame * (0.15 + layer * 0.05) + i * 0.7) * (10 - layer * 3)
                    r = (s - layer * 6) + flicker
                    # Flames rise upward
                    if angle > math.pi * 0.5 and angle < math.pi * 1.5:
                        r += 5  # Extra height on top
                    flame_pts.append((x + int(math.cos(angle) * r), y + int(math.sin(angle) * r)))
                layer_colors = [color, (255, 150, 30), (255, 220, 80)]
                pygame.draw.polygon(surface, layer_colors[layer], flame_pts)
            # White hot core
            pygame.draw.circle(surface, (255, 255, 220), (x, y), s//4)
            # Floating embers
            for i in range(5):
                ember_frame = (self.anim_frame + i * 13) % 50
                ex = x + int(math.sin(ember_frame * 0.2 + i) * 15)
                ey = y - s - ember_frame * 0.8
                ember_alpha = max(0, 255 - ember_frame * 5)
                if ember_alpha > 0:
                    pygame.draw.circle(surface, (255, 180, 50), (ex, int(ey)), 2)
                    pygame.draw.circle(surface, (255, 255, 150), (ex, int(ey)), 1)

        elif self.name == "MICROWAVE":
            # Microwave with humming animation
            hum = math.sin(self.anim_frame * 0.2) * 1
            pygame.draw.rect(surface, (70, 70, 80), (x - s + int(hum), y - s*3//4, s*2, s*3//2), 0, 6)
            # Door outline
            pygame.draw.rect(surface, (90, 90, 100), (x - s + 3 + int(hum), y - s*3//4 + 3, s*2 - 6, s*3//2 - 6), 0, 4)
            # Screen with scanline effect
            glow = abs(math.sin(self.anim_frame * 0.08)) * 80
            screen_color = (int(min(255, 80 + glow)), 255, int(min(255, 80 + glow)))
            pygame.draw.rect(surface, screen_color, (x - s + 8 + int(hum), y - s*3//4 + 8, s*2 - 16, s - 8), 0, 3)
            # Scanlines
            for sl in range(y - s*3//4 + 8, y - s*3//4 + s, 4):
                pygame.draw.line(surface, (0, 50, 0), (x - s + 8 + int(hum), sl), (x + s - 8 + int(hum), sl), 1)
            # Handle/buttons
            pygame.draw.rect(surface, (50, 50, 55), (x + s - 12 + int(hum), y - 5, 6, 20), 0, 2)
            pygame.draw.circle(surface, (200, 60, 60), (x + s - 9 + int(hum), y + 20), 3)
            # Radiation waves (expanding rings)
            for i in range(4):
                wave_r = int(15 + (self.anim_frame * 1.5 + i * 18) % 70)
                wave_surf = pygame.Surface((wave_r*2+4, wave_r*2+4), pygame.SRCALPHA)
                alpha = max(0, 90 - wave_r)
                pygame.draw.circle(wave_surf, (100, 255, 100, alpha), (wave_r+2, wave_r+2), wave_r, 2)
                surface.blit(wave_surf, (x - wave_r - 2, y - wave_r - 2))

        # === ANIMATED ANGRY EYES ===
        eye_y = y - 2
        # Pupils pulse with rage
        rage_pulse = abs(math.sin(self.anim_frame * 0.1)) * 1
        eye_r = 4 + int(rage_pulse)
        pygame.draw.circle(surface, (255, 30, 0), (x - 6, eye_y), eye_r)
        pygame.draw.circle(surface, (255, 30, 0), (x + 6, eye_y), eye_r)
        # Glowing red inner pupil
        pygame.draw.circle(surface, (255, 100, 0), (x - 6, eye_y), 2)
        pygame.draw.circle(surface, (255, 100, 0), (x + 6, eye_y), 2)
        # Eye shine
        pygame.draw.circle(surface, (255, 200, 200), (x - 7, eye_y - 1), 1)
        pygame.draw.circle(surface, (255, 200, 200), (x + 5, eye_y - 1), 1)
        # Angry eyebrows (animated — twitch)
        brow_twitch = int(math.sin(self.anim_frame * 0.15) * 1)
        pygame.draw.line(surface, (0, 0, 0), (x - 11, eye_y - 7 + brow_twitch), (x - 3, eye_y - 3), 3)
        pygame.draw.line(surface, (0, 0, 0), (x + 11, eye_y - 7 + brow_twitch), (x + 3, eye_y - 3), 3)

        # Name label with glow
        font = pygame.font.Font(None, 24)
        name_text = font.render(self.name, True, self.type["color"])
        # Text shadow
        shadow_text = font.render(self.name, True, (0, 0, 0))
        surface.blit(shadow_text, (x - shadow_text.get_width()//2 + 1, y - s - 21))
        surface.blit(name_text, (x - name_text.get_width()//2, y - s - 22))
        # "UNKILLABLE!" pulsing red
        warn_font = pygame.font.Font(None, 16)
        warn_pulse = abs(math.sin(self.anim_frame * 0.08))
        warn_color = (255, int(50 + warn_pulse * 40), int(50 + warn_pulse * 40))
        warn = warn_font.render("UNKILLABLE!", True, warn_color)
        surface.blit(warn, (x - warn.get_width()//2, y - s - 8))


# ============================================================
# MAIN GAME CLASS
# ============================================================
class PopcornGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("POPCORN - Battle Royale!")
        self.clock = pygame.time.Clock()
        self.music = MusicGenerator()
        self.current_music = None
        self.font_large = pygame.font.Font(None, 72)
        self.font_med = pygame.font.Font(None, 40)
        self.font_small = pygame.font.Font(None, 28)
        self.font_tiny = pygame.font.Font(None, 20)
        self.frame = 0

        # Arena (centered rectangle with margins for HUD)
        self.arena = (50, 60, WIDTH - 100, HEIGHT - 120)

        # Game state
        self.state = "menu"  # menu, type_select, playing, round_intro, round_end, game_over, victory
        self.round_num = 0  # 0-3
        self.player_type = 0  # which kernel type player chose
        self.kernels = []
        self.projectiles = []
        self.enemy = None
        self.particles = []
        self.shockwaves = []
        self.kill_feed = []
        self.countdown = 0
        self._go_flash = 0
        self._ability_announce = None
        self.round_timer = 0
        self.screen_shake = 0
        self.shake_intensity = 0

        # Menu
        self.menu_sel = 0
        self.type_sel = 0
        self.mode_sel = 0  # Game mode selection

        # Game modes
        self.game_mode = "classic"  # classic, blitz, endless, duos, boss_rush
        self.endless_round = 0
        self.endless_time = 0
        self.enemies = []  # for multi-boss modes

        # Scores
        self.rounds_won = 0
        self.total_pops = 0

        self.play_music("menu")

    def play_music(self, which):
        if self.current_music:
            self.current_music.stop()
        if which == "battle":
            self.current_music = self.music.play_loop(self.music.generate_battle_music())
        elif which == "menu":
            self.current_music = self.music.play_loop(self.music.generate_menu_music())
        elif which == "victory":
            self.current_music = self.music.play_once(self.music.generate_victory_music())
        elif which == "danger":
            self.current_music = self.music.play_loop(self.music.generate_danger_music())

    def setup_round(self):
        """Set up a new round based on game mode."""
        self.kernels = []
        self.projectiles = []
        self.particles = []
        self.shockwaves = []
        self.kill_feed = []
        self._danger_music_active = False
        self.enemies = []

        # Player kernel
        px = self.arena[0] + random.randint(50, self.arena[2] - 50)
        py = self.arena[1] + random.randint(50, self.arena[3] - 50)
        player = Kernel(px, py, "YOU", self.player_type, is_player=True)
        self.kernels.append(player)

        if self.game_mode == "classic":
            # 20 AI + 1 boss per round
            num_ai = 20
            names = random.sample(AI_NAMES, num_ai)
            for i in range(num_ai):
                kx = self.arena[0] + random.randint(50, self.arena[2] - 50)
                ky = self.arena[1] + random.randint(50, self.arena[3] - 50)
                ai = Kernel(kx, ky, names[i], random.randint(0, 2))
                self.kernels.append(ai)
            enemy_type = ROUND_ENEMIES[self.round_num % 4]
            self.enemy = RoundEnemy(enemy_type, self.arena)
            self.round_timer = ROUND_TIME

        elif self.game_mode == "blitz":
            # 20 AI + ALL 4 BOSSES AT ONCE! 2 minute round
            num_ai = 20
            names = random.sample(AI_NAMES, num_ai)
            for i in range(num_ai):
                kx = self.arena[0] + random.randint(50, self.arena[2] - 50)
                ky = self.arena[1] + random.randint(50, self.arena[3] - 50)
                ai = Kernel(kx, ky, names[i], random.randint(0, 2))
                self.kernels.append(ai)
            # All 4 enemies!
            for et in ROUND_ENEMIES:
                self.enemies.append(RoundEnemy(et, self.arena))
            self.enemy = self.enemies[0]  # primary for drawing/zones
            self.round_timer = 2 * 60 * 60  # 2 minutes

        elif self.game_mode == "endless":
            # 15 AI, 1 boss, gets harder each round
            num_ai = min(20, 10 + self.endless_round * 2)
            names = random.sample(AI_NAMES, min(num_ai, 20))
            for i in range(num_ai):
                kx = self.arena[0] + random.randint(50, self.arena[2] - 50)
                ky = self.arena[1] + random.randint(50, self.arena[3] - 50)
                ai = Kernel(kx, ky, names[i % 20], random.randint(0, 2))
                # AI gets tougher each round
                ai.speed += self.endless_round * 0.2
                self.kernels.append(ai)
            enemy_type = ROUND_ENEMIES[self.endless_round % 4]
            self.enemy = RoundEnemy(enemy_type, self.arena)
            # Boss gets faster each round
            self.enemy.speed += self.endless_round * 0.3
            self.enemy.fire_rate = max(15, self.enemy.fire_rate - self.endless_round * 3)
            self.round_timer = 3 * 60 * 60  # 3 minutes per endless round

        elif self.game_mode == "duos":
            # 10 AI + 2 bosses, smaller feeling (tighter)
            num_ai = 10
            names = random.sample(AI_NAMES, num_ai)
            for i in range(num_ai):
                kx = self.arena[0] + random.randint(80, self.arena[2] - 80)
                ky = self.arena[1] + random.randint(80, self.arena[3] - 80)
                ai = Kernel(kx, ky, names[i], random.randint(0, 2))
                self.kernels.append(ai)
            # 2 bosses
            idx1 = self.round_num % 4
            idx2 = (self.round_num + 1) % 4
            self.enemies = [
                RoundEnemy(ROUND_ENEMIES[idx1], self.arena),
                RoundEnemy(ROUND_ENEMIES[idx2], self.arena)
            ]
            self.enemy = self.enemies[0]
            self.round_timer = 4 * 60 * 60  # 4 minutes

        elif self.game_mode == "boss_rush":
            # Just you vs the boss! No AI kernels. Survive 60 seconds.
            enemy_type = ROUND_ENEMIES[self.round_num % 4]
            self.enemy = RoundEnemy(enemy_type, self.arena)
            # Boss is faster and fires more in boss rush
            self.enemy.speed *= 1.3
            self.enemy.fire_rate = max(10, self.enemy.fire_rate - 10)
            self.round_timer = 60 * 60  # 60 seconds
            # Give player extra HP in boss rush
            player.hp = 5
            player.max_hp = 5

        self.countdown = 180  # 3s countdown
        self.state = "playing"
        self.play_music("battle")

    def run(self):
        while True:
            self.clock.tick(FPS)
            self.frame += 1

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    self.handle_keydown(event.key)

            self.update()
            self.draw()
            pygame.display.flip()

    def handle_keydown(self, key):
        if self.state == "menu":
            if key == pygame.K_UP:
                self.menu_sel = (self.menu_sel - 1) % 3
            elif key == pygame.K_DOWN:
                self.menu_sel = (self.menu_sel + 1) % 3
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.menu_sel == 0:
                    self.state = "mode_select"
                elif self.menu_sel == 1:
                    self.state = "mode_select"  # how to play goes to mode for now
                elif self.menu_sel == 2:
                    pygame.quit()
                    sys.exit()

        elif self.state == "mode_select":
            if key == pygame.K_UP:
                self.mode_sel = (self.mode_sel - 1) % 5
            elif key == pygame.K_DOWN:
                self.mode_sel = (self.mode_sel + 1) % 5
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                modes = ["classic", "blitz", "endless", "duos", "boss_rush"]
                self.game_mode = modes[self.mode_sel]
                self.state = "type_select"
            elif key == pygame.K_ESCAPE:
                self.state = "menu"

        elif self.state == "type_select":
            if key == pygame.K_LEFT:
                self.type_sel = (self.type_sel - 1) % 3
            elif key == pygame.K_RIGHT:
                self.type_sel = (self.type_sel + 1) % 3
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self.player_type = self.type_sel
                self.round_num = 0
                self.rounds_won = 0
                self.total_pops = 0
                self.endless_round = 0
                self.endless_time = 0
                self.state = "round_intro"
            elif key == pygame.K_ESCAPE:
                self.state = "mode_select"

        elif self.state == "playing":
            if key == pygame.K_SPACE:
                # Use ability
                player = self.get_player()
                if player and player.alive:
                    player.use_ability()
            elif key == pygame.K_ESCAPE:
                self.state = "menu"
                self.play_music("menu")

        elif self.state == "round_intro":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.setup_round()

        elif self.state in ("round_end", "game_over", "victory"):
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.state == "round_end":
                    self.round_num += 1
                    if self.game_mode == "classic" and self.round_num >= 4:
                        self.state = "victory"
                        self.play_music("victory")
                    elif self.game_mode == "blitz":
                        # Blitz is 1 round only
                        self.state = "victory"
                        self.play_music("victory")
                    elif self.game_mode == "endless":
                        # Next round immediately
                        self.endless_round += 1
                        self.state = "round_intro"
                    elif self.game_mode == "duos" and self.round_num >= 4:
                        self.state = "victory"
                        self.play_music("victory")
                    elif self.game_mode == "boss_rush" and self.round_num >= 4:
                        self.state = "victory"
                        self.play_music("victory")
                    else:
                        self.state = "round_intro"
                else:
                    self.state = "menu"
                    self.play_music("menu")

    def get_player(self):
        for k in self.kernels:
            if k.is_player:
                return k
        return None

    def update(self):
        if self.state != "playing":
            return

        # Countdown
        if self.countdown > 0:
            self.countdown -= 1
            if self.countdown == 0:
                self._go_flash = 30  # Trigger "GO!" flash
            return

        # Screen shake
        if self.screen_shake > 0:
            self.screen_shake -= 1

        self.round_timer -= 1

        # Player movement
        player = self.get_player()
        if player and player.alive and not player.dashing:
            keys = pygame.key.get_pressed()
            dx, dy = 0, 0
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                dy = -1
            elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
                dy = 1
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                dx = -1
            elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                dx = 1

            if dx != 0 or dy != 0:
                dist = math.sqrt(dx*dx + dy*dy)
                player.x += (dx / dist) * player.speed
                player.y += (dy / dist) * player.speed
                player.direction = math.atan2(dy, dx)

        # Update all kernels (use nearest enemy for AI flee logic)
        all_enemies = self.enemies if self.enemies else ([self.enemy] if self.enemy else [])
        enemy_x = all_enemies[0].x if all_enemies else 0
        enemy_y = all_enemies[0].y if all_enemies else 0
        for kernel in self.kernels:
            kernel.update(self.arena, self.projectiles, enemy_x, enemy_y, self.kernels)

        # Update enemy/enemies
        all_enemies = self.enemies if self.enemies else ([self.enemy] if self.enemy else [])
        for enemy in all_enemies:
            enemy.update()
            inferno_projs = enemy.release_inferno_blast()
            if inferno_projs:
                self.projectiles.extend(inferno_projs)
            if enemy.should_fire():
                new_projs = enemy.create_projectiles(self.kernels)
                self.projectiles.extend(new_projs)
            # Boss ability!
            if enemy.should_use_ability():
                ability_projs = enemy.use_ability(
                    self.kernels, self.particles, self.shockwaves)
                self.projectiles.extend(ability_projs)
                # Show ability name on screen
                self._ability_announce = {
                    "text": enemy.type.get("ability_name", "ABILITY!"),
                    "timer": 90,
                    "color": enemy.type["color"]
                }
            # Apply ongoing zone effects
            enemy.apply_zone_effects(self.kernels, self._handle_kernel_pop)

        # Update projectiles
        for p in self.projectiles[:]:
            p.update()
            # Remove if out of arena or expired
            if (p.x < self.arena[0] - 20 or p.x > self.arena[0] + self.arena[2] + 20 or
                p.y < self.arena[1] - 20 or p.y > self.arena[1] + self.arena[3] + 20 or
                p.life <= 0):
                # Butter bomb detonates even when it expires
                if getattr(p, 'is_bomb', False):
                    self._detonate_butter_bomb(p)
                self.projectiles.remove(p)
                continue

            # Check collision with kernels
            for kernel in self.kernels:
                if not kernel.alive:
                    continue
                dist = math.sqrt((p.x - kernel.x)**2 + (p.y - kernel.y)**2)
                if dist < kernel.size + p.size:
                    # BUTTER BOMB splash on impact — doesn't deal direct damage!
                    if getattr(p, 'is_bomb', False):
                        self._detonate_butter_bomb(p)
                        if p in self.projectiles:
                            self.projectiles.remove(p)
                        break
                    popped = kernel.take_hit(p.dx, p.dy)
                    if popped:
                        self._handle_kernel_pop(
                            kernel,
                            p.from_enemy_type or (self.enemy.name if self.enemy else "?")
                        )
                    else:
                        # Hit but survived — small particles
                        for _ in range(3):
                            self.particles.append({
                                "x": kernel.x + random.randint(-5, 5),
                                "y": kernel.y + random.randint(-5, 5),
                                "life": 15,
                                "color": p.color
                            })
                        self.screen_shake = 4
                        self.shake_intensity = 3
                    if p in self.projectiles:
                        self.projectiles.remove(p)
                    break

        # Particles (with movement support)
        for p in self.particles:
            p["life"] -= 1
            if "dx" in p:
                p["x"] += p["dx"]
                p["y"] += p["dy"]
                p["dy"] += 0.1  # gravity
                if "size" in p:
                    p["size"] = max(1, p["size"] - 0.05)
        self.particles = [p for p in self.particles if p["life"] > 0]

        # Shockwaves
        for sw in self.shockwaves[:]:
            sw["radius"] += 3
            sw["alpha"] = max(0, sw["alpha"] - 8)
            if sw["radius"] >= sw["max_radius"] or sw["alpha"] <= 0:
                self.shockwaves.remove(sw)

        # Kill feed timers
        for kf in self.kill_feed[:]:
            kf["timer"] -= 1
            if kf["timer"] <= 0:
                self.kill_feed.remove(kf)

        # Check round end conditions
        alive_kernels = [k for k in self.kernels if k.alive]
        player_alive = player and player.alive

        # Switch to danger music when 5 or fewer kernels remain (not in boss_rush)
        if self.game_mode != "boss_rush":
            if len(alive_kernels) <= 5 and not getattr(self, '_danger_music_active', False):
                self._danger_music_active = True
                self.play_music("danger")

        if not player_alive:
            self.state = "game_over"
            self._danger_music_active = False
            if self.game_mode == "endless":
                self.endless_time = self.endless_round  # record how far they got
            self.play_music("menu")
        elif self.game_mode == "boss_rush":
            # Boss Rush: survive the timer = win!
            if self.round_timer <= 0:
                self.rounds_won += 1
                self.state = "round_end"
                self._danger_music_active = False
                self.play_music("victory")
        elif len(alive_kernels) <= 1:
            # Player is last standing!
            self.rounds_won += 1
            self.state = "round_end"
            self._danger_music_active = False
            self.play_music("victory")
        elif self.round_timer <= 0:
            # Time's up
            self._danger_music_active = False
            if player_alive:
                self.rounds_won += 1
                self.state = "round_end"
                self.play_music("victory")
            else:
                self.state = "game_over"
                self.play_music("menu")

    def _handle_kernel_pop(self, kernel, enemy_name=None):
        kernel.alive = False
        self.total_pops += 1
        self.screen_shake = 15
        self.shake_intensity = 8
        self.kill_feed.append({
            "name": kernel.name,
            "enemy": enemy_name or "?",
            "timer": 180
        })
        for _ in range(16):
            angle = random.uniform(0, math.pi * 2)
            spd = random.uniform(1.5, 5.0)
            self.particles.append({
                "x": kernel.x + random.randint(-5, 5),
                "y": kernel.y + random.randint(-5, 5),
                "dx": math.cos(angle) * spd,
                "dy": math.sin(angle) * spd,
                "life": 35 + random.randint(0, 15),
                "color": (255, 255, random.randint(150, 255)),
                "size": random.randint(2, 5)
            })
        self.shockwaves.append({
            "x": kernel.x,
            "y": kernel.y,
            "radius": 5,
            "max_radius": 60,
            "color": kernel.base_color,
            "alpha": 200
        })

    # ---- DRAWING ----
    def draw(self):
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "mode_select":
            self.draw_mode_select()
        elif self.state == "type_select":
            self.draw_type_select()
        elif self.state == "round_intro":
            self.draw_round_intro()
        elif self.state == "playing":
            self.draw_game()
        elif self.state == "round_end":
            self.draw_round_end()
        elif self.state == "game_over":
            self.draw_game()
            self.draw_game_over()
        elif self.state == "victory":
            self.draw_victory()

    def _detonate_butter_bomb(self, proj):
        """Butter bomb splashes — creates slippery zone + splash projectiles."""
        # Find a butter enemy to add the trail to
        zone_enemies = self.enemies if self.enemies else ([self.enemy] if self.enemy else [])
        for e in zone_enemies:
            if e.name == "BUTTER":
                e.butter_trails.append({
                    "x": proj.x, "y": proj.y, "radius": 70, "life": 420
                })
                break
        # Shockwave
        self.shockwaves.append({
            "x": proj.x, "y": proj.y,
            "radius": 5, "max_radius": 80,
            "color": (255, 220, 80), "alpha": 180
        })
        # Splash particles
        for i in range(10):
            angle = random.uniform(0, math.pi * 2)
            spd = random.uniform(1.5, 4.0)
            self.particles.append({
                "x": proj.x, "y": proj.y,
                "dx": math.cos(angle) * spd,
                "dy": math.sin(angle) * spd,
                "life": 30, "color": (255, 230, 80), "size": 4
            })
        # Small splash projectiles outward (slow, small — NOT one-hit killers)
        for i in range(6):
            angle = i * math.pi / 3
            splash = Projectile(proj.x, proj.y,
                math.cos(angle), math.sin(angle),
                2.5, (255, 230, 100), 4, "BUTTER")
            splash.life = 90  # Short range
            self.projectiles.append(splash)
        self.screen_shake = 8
        self.shake_intensity = 6

    def draw_game(self):
        self.screen.fill(COL_BG)

        # Screen shake
        sx, sy = 0, 0
        if self.screen_shake > 0:
            sx = random.randint(-self.shake_intensity, self.shake_intensity)
            sy = random.randint(-self.shake_intensity, self.shake_intensity)

        # Arena
        arena_rect = (self.arena[0] + sx, self.arena[1] + sy, self.arena[2], self.arena[3])
        pygame.draw.rect(self.screen, COL_ARENA, arena_rect, 0, 8)
        pygame.draw.rect(self.screen, COL_BORDER, arena_rect, 3, 8)

        # Arena floor pattern (subtle grid)
        for gx in range(self.arena[0], self.arena[0] + self.arena[2], 40):
            pygame.draw.line(self.screen, (65, 50, 35),
                           (gx + sx, self.arena[1] + sy),
                           (gx + sx, self.arena[1] + self.arena[3] + sy), 1)
        for gy in range(self.arena[1], self.arena[1] + self.arena[3], 40):
            pygame.draw.line(self.screen, (65, 50, 35),
                           (self.arena[0] + sx, gy + sy),
                           (self.arena[0] + self.arena[2] + sx, gy + sy), 1)

        # === DRAW BOSS ABILITY ZONES ===
        zone_enemies = self.enemies if self.enemies else ([self.enemy] if self.enemy else [])
        for zone_enemy in zone_enemies:
            # Butter slippery zones (yellow puddles)
            for bt in zone_enemy.butter_trails:
                r = int(bt["radius"])
                zone_surf = pygame.Surface((r*2+4, r*2+4), pygame.SRCALPHA)
                alpha = min(60, bt["life"] // 3)
                pygame.draw.circle(zone_surf, (255, 220, 80, alpha), (r+2, r+2), r)
                # Ripple rings
                ripple = (self.frame + int(bt["x"])) % 40
                if ripple < 30:
                    pygame.draw.circle(zone_surf, (255, 240, 120, alpha//2), (r+2, r+2), r - ripple, 1)
                self.screen.blit(zone_surf, (int(bt["x"]) + sx - r - 2, int(bt["y"]) + sy - r - 2))
                # "SLIPPERY!" text
                if bt["life"] > 200:
                    font = pygame.font.Font(None, 14)
                    slip_text = font.render("SLIPPERY!", True, (255, 230, 100))
                    self.screen.blit(slip_text, (int(bt["x"]) + sx - slip_text.get_width()//2,
                                                int(bt["y"]) + sy - 6))

            # Salt rings (closing crystal circles)
            for sr in zone_enemy.salt_rings:
                r = int(sr["radius"])
                ring_alpha = min(180, sr["life"])
                ring_surf = pygame.Surface((r*2+8, r*2+8), pygame.SRCALPHA)
                pygame.draw.circle(ring_surf, (230, 230, 255, ring_alpha), (r+4, r+4), r, 4)
                inner_alpha = max(0, min(40, 60 - sr["radius"] // 2))
                pygame.draw.circle(ring_surf, (255, 200, 200, inner_alpha), (r+4, r+4), r)
                self.screen.blit(ring_surf, (int(sr["x"]) + sx - r - 4, int(sr["y"]) + sy - r - 4))
                for i in range(8):
                    a = i * math.pi / 4 + self.frame * 0.02
                    cx = int(sr["x"]) + sx + int(math.cos(a) * r)
                    cy = int(sr["y"]) + sy + int(math.sin(a) * r)
                    pygame.draw.rect(self.screen, (240, 240, 255), (cx-2, cy-2, 4, 4))

            # Fire trail (burning patches on ground)
            for ft in zone_enemy.fire_trail:
                r = int(ft["radius"])
                fire_alpha = min(80, ft["life"] // 2)
                fire_surf = pygame.Surface((r*2+4, r*2+4), pygame.SRCALPHA)
                pygame.draw.circle(fire_surf, (255, 60, 0, fire_alpha), (r+2, r+2), r)
                pygame.draw.circle(fire_surf, (255, 150, 0, fire_alpha//2), (r+2, r+2), r - 5)
                self.screen.blit(fire_surf, (int(ft["x"]) + sx - r - 2, int(ft["y"]) + sy - r - 2))
                if ft["life"] > 30:
                    for i in range(3):
                        fx = int(ft["x"]) + sx + random.randint(-r//2, r//2)
                        fy = int(ft["y"]) + sy + random.randint(-r//2, r//2)
                        pygame.draw.circle(self.screen, (255, 200, 50), (fx, fy), 2)

            # Microwave magnetize effect
            if zone_enemy.magnetize_active:
                for kernel in self.kernels:
                    if kernel.alive:
                        kx, ky = int(kernel.x) + sx, int(kernel.y) + sy
                        ex, ey = int(zone_enemy.x) + sx, int(zone_enemy.y) + sy
                        pulse = (self.frame % 10) / 10.0
                        for t in range(5):
                            t_frac = (t + pulse) / 5.0
                            lx = int(kx + (ex - kx) * t_frac)
                            ly = int(ky + (ey - ky) * t_frac)
                            pygame.draw.circle(self.screen, (100, 255, 100), (lx, ly), 2)

            # Nuke charge-up visual
            if zone_enemy.nuke_charge > 0:
                charge_pct = 1.0 - (zone_enemy.nuke_charge / 60.0)
                charge_r = int(30 + charge_pct * 50)
                charge_surf = pygame.Surface((charge_r*2+4, charge_r*2+4), pygame.SRCALPHA)
                charge_alpha = int(100 * charge_pct)
                pygame.draw.circle(charge_surf, (255, 50, 0, charge_alpha), (charge_r+2, charge_r+2), charge_r)
                self.screen.blit(charge_surf, (int(zone_enemy.x) + sx - charge_r - 2,
                                              int(zone_enemy.y) + sy - charge_r - 2))
                font = pygame.font.Font(None, 24)
                warn = font.render("CHARGING INFERNO!", True, (255, 80, 30))
                self.screen.blit(warn, (int(self.enemy.x) + sx - warn.get_width()//2,
                                       int(self.enemy.y) + sy - 50))

        # Draw projectiles
        for p in self.projectiles:
            p.draw(self.screen)

        # Draw particles (upgraded: support size, directional, gravity)
        for p in self.particles:
            px, py = int(p["x"]) + sx, int(p["y"]) + sy
            size = p.get("size", max(1, p["life"] // 6))
            if isinstance(size, float):
                size = max(1, int(size))
            pygame.draw.circle(self.screen, p["color"], (px, py), size)
            # Glow for bright particles
            if p["life"] > 15 and size > 2:
                glow_surf = pygame.Surface((size*4+2, size*4+2), pygame.SRCALPHA)
                glow_alpha = min(60, p["life"] * 2)
                pygame.draw.circle(glow_surf, (*p["color"][:3], glow_alpha), (size*2+1, size*2+1), size*2)
                self.screen.blit(glow_surf, (px - size*2 - 1, py - size*2 - 1))

        # Draw shockwaves
        for sw in self.shockwaves:
            sw_r = int(sw["radius"])
            if sw_r > 2:
                sw_surf = pygame.Surface((sw_r*2+4, sw_r*2+4), pygame.SRCALPHA)
                sw_alpha = int(sw["alpha"])
                sw_col = sw.get("color", (255, 255, 255))
                pygame.draw.circle(sw_surf, (*sw_col[:3], sw_alpha), (sw_r+2, sw_r+2), sw_r, 3)
                self.screen.blit(sw_surf, (int(sw["x"]) + sx - sw_r - 2, int(sw["y"]) + sy - sw_r - 2))

        # Draw kernels (dead ones first for layering)
        for kernel in sorted(self.kernels, key=lambda k: (k.alive, k.is_player)):
            kernel.draw(self.screen, self.frame)

        # Draw enemies (all of them for multi-boss modes)
        draw_enemies = self.enemies if self.enemies else ([self.enemy] if self.enemy else [])
        for enemy in draw_enemies:
            enemy.draw(self.screen, self.frame)

        # HUD
        self.draw_hud()

        # Kill feed (top-right corner)
        feed_y = 65
        feed_font = pygame.font.Font(None, 18)
        for kf in self.kill_feed[-5:]:  # Show last 5
            alpha = min(255, kf["timer"] * 3)
            feed_text = f"{kf['enemy']} popped {kf['name']}!"
            feed_surf = feed_font.render(feed_text, True, (255, 150, 150))
            self.screen.blit(feed_surf, (WIDTH - feed_surf.get_width() - 10, feed_y))
            feed_y += 16

        # Countdown
        if self.countdown > 0:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 100))
            self.screen.blit(overlay, (0, 0))
            if self.countdown > 120:
                ct = "3"
                cc = (255, 80, 80)
            elif self.countdown > 60:
                ct = "2"
                cc = (255, 200, 50)
            else:
                ct = "1"
                cc = (50, 255, 100)
            scale = 1.0 + (self.countdown % 60) / 60.0 * 0.5
            cf = pygame.font.Font(None, int(120 * scale))
            rendered = cf.render(ct, True, cc)
            self.screen.blit(rendered, (WIDTH//2 - rendered.get_width()//2, HEIGHT//2 - rendered.get_height()//2))

            enemy_name = ROUND_ENEMIES[self.round_num]["name"]
            info = self.font_small.render(f"Round {self.round_num + 1}: Watch out for {enemy_name}!", True, (255, 200, 100))
            self.screen.blit(info, (WIDTH//2 - info.get_width()//2, HEIGHT//2 + 80))

        # "GO!" flash right after countdown ends
        elif hasattr(self, '_go_flash') and self._go_flash > 0:
            self._go_flash -= 1
            go_scale = 1.5 + self._go_flash / 30.0 * 0.5
            go_font = pygame.font.Font(None, int(80 * go_scale))
            go_text = go_font.render("GO!", True, (50, 255, 100))
            go_alpha = int(self._go_flash * 8)
            self.screen.blit(go_text, (WIDTH//2 - go_text.get_width()//2, HEIGHT//2 - go_text.get_height()//2))

        # Boss ability announcement
        if self._ability_announce and self._ability_announce["timer"] > 0:
            self._ability_announce["timer"] -= 1
            t = self._ability_announce["timer"]
            if t > 60:
                # Slide in
                scale = 1.2
            else:
                scale = 1.0 + t / 60.0 * 0.3
            ab_font = pygame.font.Font(None, int(36 * scale))
            ab_text = ab_font.render(self._ability_announce["text"], True, self._ability_announce["color"])
            ab_y = HEIGHT//2 - 100 + (90 - t) * 0.3
            # Dark backing
            backing = pygame.Surface((ab_text.get_width() + 20, ab_text.get_height() + 10), pygame.SRCALPHA)
            backing.fill((0, 0, 0, min(150, t * 3)))
            self.screen.blit(backing, (WIDTH//2 - backing.get_width()//2, int(ab_y) - 5))
            self.screen.blit(ab_text, (WIDTH//2 - ab_text.get_width()//2, int(ab_y)))

    def draw_hud(self):
        # Top bar
        hud_bg = pygame.Surface((WIDTH, 55), pygame.SRCALPHA)
        hud_bg.fill((0, 0, 0, 150))
        self.screen.blit(hud_bg, (0, 0))

        # Round info (mode-aware)
        if self.game_mode == "endless":
            round_text = self.font_med.render(f"ENDLESS Wave {self.endless_round + 1}", True, (100, 255, 100))
        elif self.game_mode == "blitz":
            round_text = self.font_med.render("BLITZ!", True, (255, 80, 80))
        elif self.game_mode == "boss_rush":
            round_text = self.font_med.render(f"BOSS RUSH {self.round_num + 1}/4", True, (255, 150, 50))
        elif self.game_mode == "duos":
            round_text = self.font_med.render(f"DUOS {self.round_num + 1}/4", True, (150, 150, 255))
        else:
            round_text = self.font_med.render(f"ROUND {self.round_num + 1}/4", True, (255, 200, 100))
        self.screen.blit(round_text, (10, 10))

        # Enemy name
        if self.enemy:
            enemy_text = self.font_small.render(f"vs {self.enemy.name}", True, self.enemy.type["color"])
            self.screen.blit(enemy_text, (200, 15))

        # Timer
        secs = max(0, self.round_timer // 60)
        mins = secs // 60
        secs_rem = secs % 60
        timer_color = (255, 255, 255) if secs > 30 else (255, 80, 80)
        timer_text = self.font_med.render(f"{mins}:{secs_rem:02d}", True, timer_color)
        self.screen.blit(timer_text, (WIDTH//2 - timer_text.get_width()//2, 10))

        # Alive count
        alive = sum(1 for k in self.kernels if k.alive)
        total = len(self.kernels)
        alive_text = self.font_small.render(f"Alive: {alive}/{total}", True, (200, 200, 200))
        self.screen.blit(alive_text, (WIDTH - alive_text.get_width() - 10, 5))

        # Player HP
        player = self.get_player()
        if player and player.alive:
            hp_text = self.font_small.render(f"HP: {player.hp}/{player.max_hp}", True,
                                            (80, 220, 80) if player.hp > 1 else (255, 80, 80))
            self.screen.blit(hp_text, (WIDTH - 120, 30))

        # Ability indicator (bottom)
        if player and player.alive:
            ab_y = HEIGHT - 50
            kt = KERNEL_TYPES[self.player_type]
            ab_bg = pygame.Surface((250, 45), pygame.SRCALPHA)
            ab_bg.fill((0, 0, 0, 150))
            self.screen.blit(ab_bg, (WIDTH//2 - 125, ab_y))

            if player.ability_cooldown > 0:
                cd_pct = player.ability_cooldown / kt["cooldown"]
                cd_text = self.font_small.render(f"[SPACE] {kt['name']} ({int(cd_pct * 100)}%)", True, (120, 120, 120))
                # Cooldown bar
                bar_w = 240
                fill = int(bar_w * (1 - cd_pct))
                pygame.draw.rect(self.screen, (50, 50, 50), (WIDTH//2 - 120, ab_y + 30, bar_w, 6))
                pygame.draw.rect(self.screen, kt["icon_color"], (WIDTH//2 - 120, ab_y + 30, fill, 6))
            else:
                cd_text = self.font_small.render(f"[SPACE] {kt['name']} READY!", True, kt["icon_color"])
            self.screen.blit(cd_text, (WIDTH//2 - cd_text.get_width()//2, ab_y + 5))

    def draw_menu(self):
        self.screen.fill((20, 15, 10))

        # Animated popcorn background
        for i in range(20):
            x = (self.frame * (0.3 + i * 0.15) + i * 60) % (WIDTH + 40) - 20
            y = 100 + i * 35 + math.sin(self.frame * 0.02 + i) * 12
            color = (200 + (i*3) % 55, 180 + (i*5) % 75, 80 + (i*7) % 100)
            pygame.draw.circle(self.screen, color, (int(x), int(y)), 8 + i % 4)

        # Title
        title = self.font_large.render("POPCORN", True, (255, 230, 100))
        shadow = self.font_large.render("POPCORN", True, (100, 80, 30))
        self.screen.blit(shadow, (WIDTH//2 - title.get_width()//2 + 3, 53))
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 50))

        sub = self.font_med.render("BATTLE ROYALE!", True, (255, 100, 50))
        self.screen.blit(sub, (WIDTH//2 - sub.get_width()//2, 125))

        # Kernel vs enemies illustration
        kx = WIDTH//2 - 40
        pygame.draw.circle(self.screen, (255, 220, 100), (kx, 200), 20)
        pygame.draw.circle(self.screen, (255, 240, 150), (kx, 200), 15)
        pygame.draw.circle(self.screen, (255, 255, 255), (kx - 5, 195), 4)
        pygame.draw.circle(self.screen, (255, 255, 255), (kx + 5, 195), 4)
        pygame.draw.circle(self.screen, (0, 0, 0), (kx - 5, 195), 2)
        pygame.draw.circle(self.screen, (0, 0, 0), (kx + 5, 195), 2)

        vs = self.font_small.render("VS", True, (255, 80, 80))
        self.screen.blit(vs, (WIDTH//2 - 8, 190))

        # Enemy icons
        for i, enemy in enumerate(ROUND_ENEMIES):
            ex = WIDTH//2 + 40 + i * 30
            pygame.draw.circle(self.screen, enemy["color"], (ex, 200), 12)

        # Menu options
        options = ["START GAME", "HOW TO PLAY", "QUIT"]
        for i, opt in enumerate(options):
            color = (255, 255, 100) if i == self.menu_sel else (200, 200, 200)
            prefix = ">> " if i == self.menu_sel else "   "
            text = self.font_med.render(prefix + opt, True, color)
            self.screen.blit(text, (WIDTH//2 - text.get_width()//2, 300 + i * 55))

        hint = self.font_tiny.render("Arrow Keys + ENTER", True, (100, 100, 100))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 30))

    def draw_mode_select(self):
        self.screen.fill((20, 15, 10))
        title = self.font_large.render("CHOOSE MODE!", True, (255, 230, 100))
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 30))

        modes = [
            {"name": "CLASSIC", "icon": "🏆", "desc": "4 rounds, 1 boss each. Last kernel wins!",
             "color": (255, 220, 100), "detail": "20 AI • 5 min rounds"},
            {"name": "BLITZ", "icon": "⚡", "desc": "ALL 4 BOSSES AT ONCE! Total chaos!",
             "color": (255, 80, 80), "detail": "20 AI • 2 min • 4 bosses"},
            {"name": "ENDLESS", "icon": "∞", "desc": "Survive as long as you can! Gets harder each round.",
             "color": (100, 255, 100), "detail": "Growing difficulty • 3 min rounds"},
            {"name": "DUOS", "icon": "👥", "desc": "Smaller arena, 2 bosses at a time!",
             "color": (150, 150, 255), "detail": "10 AI • 2 bosses • 4 rounds"},
            {"name": "BOSS RUSH", "icon": "💀", "desc": "Just YOU vs each boss. No AI help. Survive 60s!",
             "color": (255, 150, 50), "detail": "Solo • 5 HP • 60s per boss"},
        ]

        for i, mode in enumerate(modes):
            y_pos = 120 + i * 120
            is_selected = (i == self.mode_sel)

            # Selection box
            if is_selected:
                box_surf = pygame.Surface((700, 100), pygame.SRCALPHA)
                box_surf.fill((*mode["color"][:3], 25))
                pygame.draw.rect(box_surf, mode["color"], (0, 0, 700, 100), 3, 8)
                self.screen.blit(box_surf, (WIDTH//2 - 350, y_pos - 10))
                prefix = ">> "
            else:
                prefix = "   "

            # Mode name
            name_color = mode["color"] if is_selected else (150, 150, 150)
            name_text = self.font_med.render(prefix + mode["name"], True, name_color)
            self.screen.blit(name_text, (WIDTH//2 - 320, y_pos))

            # Description
            desc_color = (220, 220, 220) if is_selected else (120, 120, 120)
            desc_text = self.font_small.render(mode["desc"], True, desc_color)
            self.screen.blit(desc_text, (WIDTH//2 - 320, y_pos + 35))

            # Detail
            detail_color = mode["color"] if is_selected else (100, 100, 100)
            detail_text = self.font_tiny.render(mode["detail"], True, detail_color)
            self.screen.blit(detail_text, (WIDTH//2 - 320, y_pos + 60))

        # Controls hint
        hint = self.font_tiny.render("UP/DOWN to select • ENTER to confirm • ESC to go back", True, (100, 100, 100))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 30))

    def draw_type_select(self):
        self.screen.fill((20, 15, 10))
        title = self.font_large.render("CHOOSE YOUR KERNEL!", True, (255, 230, 100))
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 40))

        for i, kt in enumerate(KERNEL_TYPES):
            x = WIDTH//2 - 300 + i * 300
            y = 200

            # Card background
            selected = i == self.type_sel
            card_color = (60, 50, 40) if not selected else (80, 70, 50)
            border_color = kt["icon_color"] if selected else (100, 80, 60)
            pygame.draw.rect(self.screen, card_color, (x - 100, y, 200, 350), 0, 12)
            pygame.draw.rect(self.screen, border_color, (x - 100, y, 200, 350), 3 if selected else 1, 12)

            # Kernel preview
            preview_y = y + 80
            pygame.draw.circle(self.screen, kt["color"], (x, preview_y), 35)
            pygame.draw.circle(self.screen, tuple(min(255, c+50) for c in kt["color"]), (x, preview_y), 28)
            # Eyes
            pygame.draw.circle(self.screen, (255, 255, 255), (x - 8, preview_y - 5), 6)
            pygame.draw.circle(self.screen, (255, 255, 255), (x + 8, preview_y - 5), 6)
            pygame.draw.circle(self.screen, (0, 0, 0), (x - 8, preview_y - 5), 3)
            pygame.draw.circle(self.screen, (0, 0, 0), (x + 8, preview_y - 5), 3)
            # Smile
            pygame.draw.arc(self.screen, (0, 0, 0), (x - 6, preview_y + 3, 12, 8), math.pi, 2*math.pi, 2)

            # Ability name
            name = self.font_med.render(kt["name"], True, kt["icon_color"])
            self.screen.blit(name, (x - name.get_width()//2, y + 150))

            # Description
            desc = self.font_tiny.render(kt["desc"], True, (200, 200, 200))
            self.screen.blit(desc, (x - desc.get_width()//2, y + 195))

            # Cooldown info
            cd_secs = kt["cooldown"] // 60
            cd = self.font_tiny.render(f"Cooldown: {cd_secs}s", True, (150, 150, 150))
            self.screen.blit(cd, (x - cd.get_width()//2, y + 220))

            if selected:
                arrow_y = y - 15 + int(math.sin(self.frame * 0.1) * 5)
                pygame.draw.polygon(self.screen, (255, 255, 100),
                                  [(x, arrow_y + 10), (x - 8, arrow_y), (x + 8, arrow_y)])

        hint = self.font_small.render("LEFT/RIGHT to choose, ENTER to select", True, (150, 150, 150))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 50))

    def draw_round_intro(self):
        self.screen.fill((20, 15, 10))

        # Mode-specific header
        if self.game_mode == "blitz":
            round_text = self.font_large.render("BLITZ MODE!", True, (255, 80, 80))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 80))
            sub = self.font_med.render("ALL 4 BOSSES AT ONCE!", True, (255, 150, 50))
            self.screen.blit(sub, (WIDTH//2 - sub.get_width()//2, 160))
            # Show all enemy icons
            for i, et in enumerate(ROUND_ENEMIES):
                x = WIDTH//2 - 120 + i * 80
                pygame.draw.circle(self.screen, et["color"], (x, 300), 35)
                name = self.font_tiny.render(et["name"], True, et["color"])
                self.screen.blit(name, (x - name.get_width()//2, 345))
            stats = self.font_tiny.render("20 AI kernels • 2 minutes • TOTAL CHAOS", True, (200, 200, 200))
            self.screen.blit(stats, (WIDTH//2 - stats.get_width()//2, 420))
        elif self.game_mode == "endless":
            round_text = self.font_large.render(f"ENDLESS - WAVE {self.endless_round + 1}", True, (100, 255, 100))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 80))
            enemy = ROUND_ENEMIES[self.endless_round % 4]
            enemy_name = self.font_med.render(f"vs {enemy['name']}", True, enemy["color"])
            self.screen.blit(enemy_name, (WIDTH//2 - enemy_name.get_width()//2, 180))
            pygame.draw.circle(self.screen, enemy["color"], (WIDTH//2, 300), 50)
            diff = self.font_small.render(f"Difficulty: {'★' * min(5, self.endless_round + 1)}", True, (255, 200, 50))
            self.screen.blit(diff, (WIDTH//2 - diff.get_width()//2, 380))
            info = self.font_tiny.render(f"{min(20, 10 + self.endless_round * 2)} AI • 3 min • Boss speed +{int(self.endless_round * 30)}%", True, (150, 150, 150))
            self.screen.blit(info, (WIDTH//2 - info.get_width()//2, 420))
        elif self.game_mode == "boss_rush":
            round_text = self.font_large.render(f"BOSS RUSH {self.round_num + 1}/4", True, (255, 150, 50))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 80))
            enemy = ROUND_ENEMIES[self.round_num % 4]
            enemy_name = self.font_med.render(f"1v1 vs {enemy['name']}", True, enemy["color"])
            self.screen.blit(enemy_name, (WIDTH//2 - enemy_name.get_width()//2, 180))
            pygame.draw.circle(self.screen, enemy["color"], (WIDTH//2, 300), 50)
            info = self.font_tiny.render("SOLO • 5 HP • Survive 60 seconds!", True, (255, 100, 100))
            self.screen.blit(info, (WIDTH//2 - info.get_width()//2, 400))
        elif self.game_mode == "duos":
            round_text = self.font_large.render(f"DUOS - ROUND {self.round_num + 1}", True, (150, 150, 255))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 80))
            idx1 = self.round_num % 4
            idx2 = (self.round_num + 1) % 4
            e1, e2 = ROUND_ENEMIES[idx1], ROUND_ENEMIES[idx2]
            vs_text = self.font_med.render(f"vs {e1['name']} & {e2['name']}", True, (200, 200, 255))
            self.screen.blit(vs_text, (WIDTH//2 - vs_text.get_width()//2, 180))
            pygame.draw.circle(self.screen, e1["color"], (WIDTH//2 - 80, 300), 40)
            pygame.draw.circle(self.screen, e2["color"], (WIDTH//2 + 80, 300), 40)
            info = self.font_tiny.render("10 AI • 2 bosses • 4 min", True, (150, 150, 150))
            self.screen.blit(info, (WIDTH//2 - info.get_width()//2, 400))
        else:
            # Classic
            enemy = ROUND_ENEMIES[self.round_num % 4]
            round_text = self.font_large.render(f"ROUND {self.round_num + 1}", True, (255, 200, 100))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 100))
            enemy_name = self.font_med.render(f"vs {enemy['name']}", True, enemy["color"])
            self.screen.blit(enemy_name, (WIDTH//2 - enemy_name.get_width()//2, 200))
            desc = self.font_small.render(enemy["desc"], True, (200, 200, 200))
            self.screen.blit(desc, (WIDTH//2 - desc.get_width()//2, 260))
            pygame.draw.circle(self.screen, enemy["color"], (WIDTH//2, 370), 50)
            stats = self.font_tiny.render(f"20 AI kernels • 5 min • {enemy['name']} wants you POPPED!", True, (150, 150, 150))
            self.screen.blit(stats, (WIDTH//2 - stats.get_width()//2, 450))

        hint = self.font_small.render("Press ENTER to begin!", True, (255, 255, 100))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 60))

    def draw_round_end(self):
        self.screen.fill((20, 15, 10))

        text = self.font_large.render("ROUND COMPLETE!", True, (255, 215, 0))
        self.screen.blit(text, (WIDTH//2 - text.get_width()//2, 100))

        player = self.get_player()
        alive = sum(1 for k in self.kernels if k.alive)
        popped = 21 - alive

        stats = []
        total_kernels = len(self.kernels)
        alive = sum(1 for k in self.kernels if k.alive)
        popped = total_kernels - alive
        max_hp = 5 if self.game_mode == "boss_rush" else 3

        if self.game_mode == "endless":
            stats = [
                f"Wave {self.endless_round + 1} complete!",
                f"Kernels popped: {popped}/{total_kernels}",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
                f"Waves survived: {self.endless_round + 1}",
            ]
        elif self.game_mode == "boss_rush":
            stats = [
                f"You survived {ROUND_ENEMIES[self.round_num % 4]['name']}!",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
                f"Bosses beaten: {self.rounds_won}/4",
            ]
        elif self.game_mode == "blitz":
            stats = [
                "You survived the BLITZ!",
                f"Kernels popped: {popped}/{total_kernels}",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
            ]
        else:
            stats = [
                f"You survived Round {self.round_num + 1}!",
                f"Kernels popped: {popped}/{total_kernels}",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
                f"Rounds won: {self.rounds_won}/4",
            ]
        for i, s in enumerate(stats):
            color = (200, 255, 200) if i == 0 else (200, 200, 200)
            st = self.font_med.render(s, True, color)
            self.screen.blit(st, (WIDTH//2 - st.get_width()//2, 220 + i * 50))

        # Hint
        if self.game_mode == "endless":
            hint = self.font_small.render("Press ENTER for next wave!", True, (255, 255, 100))
        elif self.game_mode == "blitz":
            hint = self.font_small.render("Press ENTER for VICTORY!", True, (255, 255, 100))
        elif self.round_num + 1 >= 4:
            hint = self.font_small.render("Press ENTER for FINAL RESULTS!", True, (255, 255, 100))
        else:
            next_enemy = ROUND_ENEMIES[(self.round_num + 1) % 4]["name"]
            hint = self.font_small.render(f"Press ENTER for Round {self.round_num + 2} vs {next_enemy}!", True, (255, 255, 100))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 60))

    def draw_game_over(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        text = self.font_large.render("YOU GOT POPPED!", True, (255, 80, 80))
        self.screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT//2 - 80))

        enemy_name = ROUND_ENEMIES[self.round_num % 4]["name"]
        if self.game_mode == "endless":
            reason = self.font_med.render(f"{enemy_name} got you in Wave {self.endless_round + 1}!", True, (255, 200, 100))
        elif self.game_mode == "boss_rush":
            reason = self.font_med.render(f"{enemy_name} popped you! 1v1 is TOUGH!", True, (255, 200, 100))
        else:
            reason = self.font_med.render(f"{enemy_name} got you in Round {self.round_num + 1}!", True, (255, 200, 100))
        self.screen.blit(reason, (WIDTH//2 - reason.get_width()//2, HEIGHT//2 - 10))

        if self.game_mode == "endless":
            stats = self.font_small.render(f"Waves survived: {self.endless_round}  |  Total pops seen: {self.total_pops}", True, (200, 200, 200))
        else:
            stats = self.font_small.render(f"Rounds survived: {self.rounds_won}  |  Total pops seen: {self.total_pops}", True, (200, 200, 200))
        self.screen.blit(stats, (WIDTH//2 - stats.get_width()//2, HEIGHT//2 + 40))

        hint = self.font_small.render("Press ENTER to return to menu", True, (200, 200, 200))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT//2 + 90))

    def draw_victory(self):
        self.screen.fill((20, 15, 10))

        # Confetti!
        for i in range(30):
            x = (self.frame * (0.5 + i * 0.3) + i * 40) % WIDTH
            y = (self.frame * (1 + i * 0.2) + i * 30) % HEIGHT
            color = [(255, 100, 100), (100, 255, 100), (100, 100, 255), (255, 255, 100)][i % 4]
            pygame.draw.rect(self.screen, color, (int(x), int(y), 6, 6))

        text = self.font_large.render("CHAMPION!", True, (255, 215, 0))
        self.screen.blit(text, (WIDTH//2 - text.get_width()//2, 100))

        sub = self.font_med.render("You survived all 4 rounds!", True, (200, 255, 200))
        self.screen.blit(sub, (WIDTH//2 - sub.get_width()//2, 200))

        # Big kernel celebration
        kx, ky = WIDTH//2, 320
        bounce = abs(math.sin(self.frame * 0.08)) * 15
        pygame.draw.circle(self.screen, (255, 230, 100), (kx, int(ky - bounce)), 45)
        pygame.draw.circle(self.screen, (255, 245, 170), (kx, int(ky - bounce)), 35)
        pygame.draw.circle(self.screen, (255, 255, 255), (kx - 12, int(ky - bounce - 8)), 8)
        pygame.draw.circle(self.screen, (255, 255, 255), (kx + 12, int(ky - bounce - 8)), 8)
        pygame.draw.circle(self.screen, (0, 0, 0), (kx - 12, int(ky - bounce - 8)), 4)
        pygame.draw.circle(self.screen, (0, 0, 0), (kx + 12, int(ky - bounce - 8)), 4)
        # Big smile
        pygame.draw.arc(self.screen, (0, 0, 0), (kx - 12, int(ky - bounce + 5), 24, 14), math.pi, 2*math.pi, 2)
        # Crown!
        crown_y = int(ky - bounce - 50)
        pts = [(kx-15, crown_y+12), (kx-12, crown_y), (kx-4, crown_y+8),
               (kx, crown_y-5), (kx+4, crown_y+8), (kx+12, crown_y), (kx+15, crown_y+12)]
        pygame.draw.polygon(self.screen, (255, 215, 0), pts)

        stats = self.font_med.render(f"Rounds won: {self.rounds_won}/4  |  Total pops: {self.total_pops}", True, (200, 200, 200))
        self.screen.blit(stats, (WIDTH//2 - stats.get_width()//2, 420))

        hint = self.font_small.render("Press ENTER to return to menu", True, (200, 200, 200))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 60))


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    game = PopcornGame()
    game.run()
