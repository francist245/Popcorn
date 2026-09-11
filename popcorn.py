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
import uuid
from array import array

from popcorn_audio import AudioManager
from popcorn_config import (
    FPS,
    HEIGHT,
    MAX_BOSS_MINIONS,
    MAX_PARTICLES,
    MAX_PROJECTILES,
    MAX_SHOCKWAVES,
    OPENING_COUNTDOWN_SECONDS,
    PLAYER_FIRE_SECONDS,
    PLAYER_PROJECTILE_DAMAGE,
    PLAYER_PROJECTILE_SPEED as PLAYER_PROJECTILE_SPEED_PER_SECOND,
    ROUND_SECONDS,
    WIDTH,
)
from popcorn_input import Action, action_for_event
from popcorn_profile import ProfileStore
from popcorn_render import RenderCache
from popcorn_runtime import ProjectileGrid, RuntimeContext, write_crash_log

pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

_FONT_CACHE = {}
_SURFACE_CACHE = {}


def get_font(size):
    if size not in _FONT_CACHE:
        _FONT_CACHE[size] = pygame.font.Font(None, size)
    return _FONT_CACHE[size]


def cached_circle(radius, color, width=0):
    key = ("circle", radius, color, width)
    if key not in _SURFACE_CACHE:
        surface = pygame.Surface(
            (radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(
            surface, color, (radius + 2, radius + 2), radius, width)
        _SURFACE_CACHE[key] = surface
    return _SURFACE_CACHE[key]


def cached_ellipse(width, height, color):
    key = ("ellipse", width, height, color)
    if key not in _SURFACE_CACHE:
        surface = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.ellipse(surface, color, (0, 0, width, height))
        _SURFACE_CACHE[key] = surface
    return _SURFACE_CACHE[key]

# ============================================================
# CONSTANTS
# ============================================================
ROUND_TIME = ROUND_SECONDS["classic"] * FPS
PLAYER_FIRE_RATE = PLAYER_FIRE_SECONDS * FPS
PLAYER_PROJECTILE_SPEED = PLAYER_PROJECTILE_SPEED_PER_SECOND / FPS
OPENING_COUNTDOWN_FRAMES = int(OPENING_COUNTDOWN_SECONDS * FPS)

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

# Round bosses
ROUND_ENEMIES = [
    {"name": "BUTTER", "color": (255, 220, 80), "desc": "Slippery and deadly!",
     "speed": 2.2, "fire_rate": 70, "proj_speed": 4.5, "proj_color": (255, 230, 100),
     "size": 30, "proj_size": 8, "ability_cooldown": 360, "max_hp": 1800,
     "ability_name": "BUTTER BOMB", "ability_desc": "Creates huge slippery zones!"},
    {"name": "SALT", "color": (230, 230, 240), "desc": "Showers you with crystals!",
     "speed": 2.35, "fire_rate": 40, "proj_speed": 4.6, "proj_color": (240, 240, 255),
     "size": 25, "proj_size": 5, "ability_cooldown": 420, "max_hp": 1750,
     "spread_offsets": (-0.18, 0, 0.18),
     "ring_radius": 90, "ring_life": 180, "ring_close_speed": 0.3,
     "ring_edge_width": 10, "ring_push": 0.8,
     "ability_name": "SALT RING", "ability_desc": "Traps kernels in closing rings!"},
    {"name": "FIRE", "color": (255, 80, 20), "desc": "Burns everything in its path!",
     "speed": 2.8, "fire_rate": 40, "proj_speed": 6.0, "proj_color": (255, 120, 30),
     "size": 35, "proj_size": 10, "ability_cooldown": 420, "max_hp": 2200,
     "ability_name": "INFERNO", "ability_desc": "Charges up a massive fire blast!"},
    {"name": "MICROWAVE", "color": (150, 255, 150), "desc": "Radiation waves everywhere!",
     "speed": 1.5, "fire_rate": 90, "proj_speed": 3.0, "proj_color": (100, 255, 100),
     "size": 45, "proj_size": 15, "ability_cooldown": 480, "max_hp": 2300,
     "ability_name": "MAGNETIZE", "ability_desc": "Pulls all kernels toward it!"},
    {"name": "CARAMEL", "color": (190, 105, 45), "desc": "Sticky, glossy, and sugar-rushed!",
     "speed": 2.4, "fire_rate": 48, "proj_speed": 4.8, "proj_color": (225, 135, 55),
     "size": 38, "proj_size": 8, "ability_cooldown": 330, "max_hp": 2100,
     "ability_name": "CARAMEL CASCADE", "ability_desc": "Blankets the arena in sticky caramel!"},
]
BOSS_COUNT = len(ROUND_ENEMIES)

GAME_MODE_OPTIONS = (
    {
        "key": "classic",
        "name": "CLASSIC",
        "desc": f"{BOSS_COUNT} escalating boss battles!",
        "color": (255, 220, 100),
        "detail": "20 AI - 90 sec - Defeat the boss",
    },
    {
        "key": "blitz",
        "name": "BLITZ",
        "desc": f"ALL {BOSS_COUNT} BOSSES! Staggered chaos!",
        "color": (255, 80, 80),
        "detail": f"20 AI - 75 sec - {BOSS_COUNT} weaker bosses",
    },
    {
        "key": "endless",
        "name": "ENDLESS",
        "desc": "Survive as long as you can! Gets harder each round.",
        "color": (100, 255, 100),
        "detail": "Growing difficulty - 90 sec waves",
    },
    {
        "key": "duos",
        "name": "DUOS",
        "desc": "Smaller arena, 2 bosses at a time!",
        "color": (150, 150, 255),
        "detail": "10 AI - 2 bosses - 90 sec",
    },
    {
        "key": "boss_rush",
        "name": "BOSS RUSH",
        "desc": "Just YOU vs each full-strength boss!",
        "color": (255, 100, 100),
        "detail": "5 HP - No AI - Pure skill",
    },
    {
        "key": "caramel_showdown",
        "name": "CARAMEL'S SHOWDOWN",
        "desc": "Jump straight into one sticky final battle!",
        "color": (225, 135, 55),
        "detail": "8 AI allies - 5 HP - 90 sec",
    },
)
GAME_MODE_KEYS = tuple(mode["key"] for mode in GAME_MODE_OPTIONS)
CARAMEL_SHOWDOWN_AI_COUNT = 8
CARAMEL_SHOWDOWN_PLAYER_HP = 5

BOSS_MINION_TYPES = {
    "BUTTER": {
        "name": "Butter Blob", "style": "lob", "color": (255, 225, 90),
        "hp": 24, "size": 11, "speed": 1.2, "attack_rate": 120,
    },
    "SALT": {
        "name": "Salt Shard", "style": "spread", "color": (235, 240, 255),
        "hp": 18, "size": 10, "speed": 0.65, "attack_rate": 135,
    },
    "FIRE": {
        "name": "Ember Pop", "style": "radial", "color": (255, 110, 35),
        "hp": 28, "size": 10, "speed": 1.4, "attack_rate": 135,
    },
    "MICROWAVE": {
        "name": "Static Spark", "style": "cross", "color": (120, 255, 150),
        "hp": 30, "size": 12, "speed": 1.0, "attack_rate": 115,
    },
    "CARAMEL": {
        "name": "Toffee Imp", "style": "fan", "color": (225, 130, 55),
        "hp": 32, "size": 12, "speed": 1.6, "attack_rate": 100,
    },
}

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
        total_frames = int(max_end * self.sample_rate)
        mixed_samples = [0] * (total_frames * 2)

        for sound, start in layers:
            samples = array("h")
            samples.frombytes(sound.get_raw())
            if sys.byteorder != "little":
                samples.byteswap()
            offset = int(start * self.sample_rate) * 2
            for sample_index, sample in enumerate(samples):
                output_index = offset + sample_index
                if output_index >= len(mixed_samples):
                    break
                mixed_samples[output_index] += sample

        output = array(
            "h",
            (max(-32768, min(32767, sample)) for sample in mixed_samples),
        )
        if sys.byteorder != "little":
            output.byteswap()
        return pygame.mixer.Sound(buffer=output.tobytes())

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
    def __init__(self, x, y, dx, dy, speed, color, size, from_enemy_type="",
                 owner="enemy", damage=1, fx_rng=None):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.speed = speed
        self.color = color
        self.size = size
        self.from_enemy_type = from_enemy_type
        self.owner = owner
        self.damage = damage
        self.fx_rng = fx_rng or random.Random()
        self.life = 600  # 10 seconds max
        self.trail = []

    def update(self):
        target = getattr(self, "target", None)
        if self.owner == "player" and target and target.alive:
            dx = target.x - self.x
            dy = target.y - self.y
            distance = math.sqrt(dx * dx + dy * dy)
            if distance > 0:
                self.dx = dx / distance
                self.dy = dy / distance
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
            glow_surf = cached_circle(glow_r, (255, 200, 0, 50))
            surface.blit(glow_surf, (x - glow_r - 2, y - glow_r - 2))
            # Main body (round butter glob)
            pygame.draw.circle(surface, (255, 210, 40), (x, y), s + int(wobble))
            pygame.draw.circle(surface, (255, 240, 100), (x, y), s - 4 + int(wobble))
            # Shiny highlight
            pygame.draw.circle(surface, (255, 255, 200), (x - s//3, y - s//3), 4)
            pygame.draw.circle(surface, (255, 255, 255), (x - s//3, y - s//3), 2)
            # "BOMB" text above
            font = get_font(16)
            bomb_text = font.render("BOMB!", True, (255, 80, 80))
            surface.blit(bomb_text, (x - bomb_text.get_width()//2, y - s - 14))
            # Drip trail
            for i, (tx, ty) in enumerate(self.trail):
                drip_r = max(2, int(6 * (i+1) / len(self.trail))) if self.trail else 2
                pygame.draw.circle(surface, (255, 220, 60), (int(tx), int(ty)), drip_r)
            return
        if getattr(self, "is_caramel_bomb", False):
            x, y = int(self.x), int(self.y)
            pulse = 2 + int(abs(math.sin(self.life * 0.14)) * 4)
            glow = cached_circle(
                self.size + 10, (220, 120, 40, 55))
            surface.blit(
                glow,
                (x - self.size - 12, y - self.size - 12),
            )
            pygame.draw.circle(
                surface, (125, 65, 25), (x, y), self.size + pulse)
            pygame.draw.circle(
                surface, (225, 135, 55), (x, y), self.size)
            pygame.draw.circle(
                surface, (255, 220, 140),
                (x - self.size // 3, y - self.size // 3),
                max(2, self.size // 4),
            )
            label = get_font(15).render("STICKY!", True, (255, 235, 170))
            surface.blit(
                label, (x - label.get_width() // 2, y - self.size - 15))
            return

        # Trail with sparkles
        for i, (tx, ty) in enumerate(self.trail):
            alpha = (i + 1) / len(self.trail)
            r = max(1, int(self.size * alpha * 0.7))
            trail_color = tuple(min(255, int(c * alpha * 0.6)) for c in self.color)
            pygame.draw.circle(surface, trail_color, (int(tx), int(ty)), r)
            # Tiny sparkle dots along trail
            if i % 2 == 0:
                spark_off_x = self.fx_rng.randint(-3, 3)
                spark_off_y = self.fx_rng.randint(-3, 3)
                pygame.draw.circle(surface, (255, 255, 220), (int(tx) + spark_off_x, int(ty) + spark_off_y), 1)

        # Outer glow (pulsating)
        pulse = abs(math.sin(self.life * 0.15)) * 0.4 + 0.6
        glow_r = int(self.size * 2 * pulse)
        glow_alpha = int(40 * pulse)
        glow_surf = cached_circle(
            glow_r, (*self.color[:3], glow_alpha))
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
    def __init__(self, x, y, name, kernel_type, is_player=False,
                 rng=None, fx_rng=None):
        self.rng = rng or random.Random()
        self.fx_rng = fx_rng or random.Random()
        self.x = x
        self.y = y
        self.name = name
        self.kernel_type = kernel_type  # 0=Shield, 1=Heal, 2=Dash
        self.is_player = is_player
        self.alive = True
        self.hp = 3  # 3 hits to pop
        self.max_hp = 3
        self.speed = 3.0 if is_player else 2.0 + self.rng.random() * 1.0
        self.size = 14
        self.direction = self.rng.random() * math.pi * 2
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
        self.sticky_timer = 0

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
            tint = self.rng.randint(-30, 30)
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
                    "x": self.x + self.fx_rng.randint(-8, 8),
                    "y": self.y,
                    "vy": -self.fx_rng.uniform(0.5, 2.0),
                    "life": 30 + self.fx_rng.randint(0, 15),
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
        if self.sticky_timer > 0:
            self.sticky_timer -= 1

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
            before_x, before_y = self.x, self.y
            self.ai_update(arena_rect, projectiles, enemy_x, enemy_y, all_kernels)
            if self.sticky_timer > 0:
                self.x = before_x + (self.x - before_x) * 0.55
                self.y = before_y + (self.y - before_y) * 0.55

        # Keep in arena
        margin = self.size + 5
        self.x = max(arena_rect[0] + margin, min(arena_rect[0] + arena_rect[2] - margin, self.x))
        self.y = max(arena_rect[1] + margin, min(arena_rect[1] + arena_rect[3] - margin, self.y))

    def ai_update(self, arena_rect, projectiles, enemy_x, enemy_y, all_kernels):
        # Dodge projectiles (high priority)
        closest_proj = None
        closest_dist = 150
        threat_projectiles = (
            projectiles.nearby(self.x, self.y)
            if hasattr(projectiles, "nearby")
            else projectiles
        )
        for p in threat_projectiles:
            if p.owner == "player":
                continue
            d = math.sqrt((p.x - self.x)**2 + (p.y - self.y)**2)
            if d < closest_dist:
                closest_dist = d
                closest_proj = p

        if closest_proj and closest_dist < 100:
            # Dodge perpendicular to projectile direction
            dodge_angle = math.atan2(closest_proj.dy, closest_proj.dx) + math.pi/2
            if self.rng.random() < 0.5:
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
                    self.ai_dodge_timer = self.rng.randint(30, 90)
                    self.ai_target_x = self.rng.randint(arena_rect[0] + 50, arena_rect[0] + arena_rect[2] - 50)
                    self.ai_target_y = self.rng.randint(arena_rect[1] + 50, arena_rect[1] + arena_rect[3] - 50)

                dx = self.ai_target_x - self.x
                dy = self.ai_target_y - self.y
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > 5:
                    self.x += (dx / dist) * self.speed * 0.7
                    self.y += (dy / dist) * self.speed * 0.7
                    self.direction = math.atan2(dy, dx)

        # Random ability use
        if self.rng.random() < self.ai_ability_chance and self.ability_cooldown <= 0:
            self.use_ability()

    def draw(self, surface, frame, reduced_flash=False):
        if self.popping:
            # === EPIC POP EXPLOSION ===
            progress = self.pop_frame / 45.0

            # Phase 1: White flash (first 5 frames)
            if self.pop_frame < 5 and not reduced_flash:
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
                font = get_font(int(32 * scale))
                pop_text = font.render("POP!", True, (255, 255, 100))
                text_y = int(self.y) - 30 - self.pop_frame * 1.5
                surface.blit(pop_text, (int(self.x) - pop_text.get_width()//2, int(text_y)))

            # Smoke puffs (later frames)
            if 10 < self.pop_frame < 35:
                for i in range(3):
                    smoke_angle = self.fx_rng.uniform(0, math.pi * 2)
                    smoke_dist = self.fx_rng.uniform(5, progress * 30)
                    sx = self.x + math.cos(smoke_angle) * smoke_dist
                    sy = self.y + math.sin(smoke_angle) * smoke_dist
                    smoke_r = self.fx_rng.randint(3, 7)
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
        shadow_surf = cached_ellipse(
            stretch_x * 2 + 6, 8, (0, 0, 0, 50))
        surface.blit(shadow_surf, (x - stretch_x - 3, y + stretch_y + 2 + int(shadow_bounce)))

        # === KERNEL BODY (distinct shapes per type!) ===
        body_color = self.base_color
        if self.dashing:
            body_color = (255, 255, 200)
        if self.hit_flash > 0 and not reduced_flash:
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
            font = get_font(18)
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
            font = get_font(16)
            name_surf = font.render(self.name, True, (200, 200, 200))
            surface.blit(name_surf, (x - name_surf.get_width()//2, y - s - 14))
        else:
            # Player "YOU" with bouncing arrow
            font = get_font(20)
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
            font = get_font(12)
            ready_surf = font.render("READY!", True, (100, 255, 100))
            surface.blit(ready_surf, (x - ready_surf.get_width()//2, y + s + 12))


# ============================================================
# ROUND ENEMY
# ============================================================
class RoundEnemy:
    def __init__(self, enemy_type, arena_rect, hp_scale=1.0,
                 activation_delay=0, rng=None, fx_rng=None):
        self.rng = rng or random.Random()
        self.fx_rng = fx_rng or random.Random()
        self.type = enemy_type
        self.x = arena_rect[0] + arena_rect[2] // 2
        self.y = arena_rect[1] + arena_rect[3] // 2
        self.base_speed = enemy_type["speed"]
        self.base_fire_rate = enemy_type["fire_rate"]
        self.base_ability_cooldown = enemy_type.get("ability_cooldown", 300)
        self.speed = self.base_speed
        self.fire_rate = self.base_fire_rate
        self.fire_timer = 0
        self.size = enemy_type["size"]
        self.arena = arena_rect
        self.direction = self.rng.random() * math.pi * 2
        self.target_x = self.x
        self.target_y = self.y
        self.wander_timer = 0
        self.anim_frame = 0
        self.name = enemy_type["name"]
        self.warning_flash = 0
        self.max_hp = max(1, int(enemy_type.get("max_hp", 1800) * hp_scale))
        self.hp = self.max_hp
        self.alive = True
        self.phase = 1
        self.phase_changed = None
        self.hit_flash = 0
        self.activation_delay = activation_delay
        self.minions_spawned = 0

        # === BOSS ABILITIES ===
        self.ability_timer = 0
        self.ability_cooldown = self.base_ability_cooldown
        self.ability_active = False
        self.ability_duration = 0

        # Butter: slippery trail zones
        self.butter_trails = []  # list of {x, y, radius, life}

        # Salt: ring trap
        self.salt_rings = []  # list of {x, y, radius, life, closing}

        # Fire: burning trail
        self.fire_trail = []  # list of {x, y, life, radius}
        self.caramel_pools = []  # list of {x, y, life, radius}

        # Microwave: magnetize pull
        self.magnetize_active = False
        self.magnetize_timer = 0
        self.nuke_charge = 0  # charging up nuke pulse
        self.inferno_pending = False

    def clear_hazards(self):
        self.butter_trails.clear()
        self.salt_rings.clear()
        self.fire_trail.clear()
        self.caramel_pools.clear()
        self.magnetize_active = False
        self.magnetize_timer = 0
        self.nuke_charge = 0
        self.inferno_pending = False

    def take_damage(self, amount):
        if not self.alive or self.activation_delay > 0 or amount <= 0:
            return False

        self.hp = max(0, self.hp - amount)
        self.hit_flash = 5
        hp_ratio = self.hp / self.max_hp
        new_phase = 3 if hp_ratio <= 0.33 else 2 if hp_ratio <= 0.66 else 1
        if new_phase != self.phase:
            self.phase = new_phase
            self.phase_changed = self.phase
            if self.phase == 2:
                self.speed = self.base_speed * 1.15
                self.fire_rate = max(12, int(self.base_fire_rate * 0.85))
                self.ability_cooldown = max(120, int(self.base_ability_cooldown * 0.9))
            elif self.phase == 3:
                self.speed = self.base_speed * 1.35
                self.fire_rate = max(10, int(self.base_fire_rate * 0.7))
                self.ability_cooldown = max(90, int(self.base_ability_cooldown * 0.75))

        if self.hp == 0:
            self.alive = False
            return True
        return False

    def update(self):
        if not self.alive:
            return
        if self.activation_delay > 0:
            self.activation_delay -= 1
            return
        self.anim_frame += 1
        if self.hit_flash > 0:
            self.hit_flash -= 1
        self.fire_timer += 1
        self.ability_timer += 1

        # Wander around arena menacingly
        self.wander_timer -= 1
        if self.wander_timer <= 0:
            self.wander_timer = self.rng.randint(60, 180)
            self.target_x = self.rng.randint(self.arena[0] + 80, self.arena[0] + self.arena[2] - 80)
            self.target_y = self.rng.randint(self.arena[1] + 80, self.arena[1] + self.arena[3] - 80)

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

        for pool in self.caramel_pools[:]:
            pool["life"] -= 1
            if pool["life"] <= 0:
                self.caramel_pools.remove(pool)

        # Butter — leave slippery patches periodically
        if self.name == "BUTTER" and self.anim_frame % 30 == 0:
            self.butter_trails.append({"x": self.x, "y": self.y, "radius": 35, "life": 300})

        # Salt rings close in
        for sr in self.salt_rings[:]:
            sr["life"] -= 1
            if sr["closing"]:
                sr["radius"] = max(
                    15,
                    sr["radius"] - sr.get("close_speed", 0.5),
                )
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
        if not self.alive:
            return False
        if self.fire_timer >= self.fire_rate:
            self.fire_timer = 0
            self.warning_flash = 8
            return True
        return False

    def should_use_ability(self):
        """Check if boss should use special ability."""
        if not self.alive:
            return False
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
            target = self.rng.choice(alive_kernels)
            dx = target.x - self.x
            dy = target.y - self.y
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > 0:
                bomb = Projectile(self.x, self.y, dx/dist, dy/dist,
                    3.5, (255, 200, 0), 18, "BUTTER_BOMB",
                    fx_rng=self.fx_rng)
                bomb.is_bomb = True
                bomb.bomb_target_x = target.x
                bomb.bomb_target_y = target.y
                bomb.life = 300
                projs.append(bomb)

        elif self.name == "SALT":
            # SALT RING TRAP — encircles a kernel with closing ring of salt
            target = self.rng.choice(alive_kernels)
            radius = self.type.get("ring_radius", 80)
            self.salt_rings.append({
                "x": target.x, "y": target.y,
                "radius": radius,
                "life": self.type.get("ring_life", 240),
                "closing": True,
                "close_speed": self.type.get("ring_close_speed", 0.5),
                "edge_width": self.type.get("ring_edge_width", 12),
                "push": self.type.get("ring_push", 1.5),
            })
            # Also creates a burst when the ring appears
            for i in range(8):
                angle = i * math.pi / 4
                px = target.x + math.cos(angle) * radius
                py = target.y + math.sin(angle) * radius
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
                "radius": 8, "max_radius": 200,
                "color": (100, 255, 100), "alpha": 100
            })
        elif self.name == "CARAMEL":
            targets = self.rng.sample(
                alive_kernels, min(3, len(alive_kernels)))
            for target in targets:
                dx = target.x - self.x
                dy = target.y - self.y
                distance = math.sqrt(dx * dx + dy * dy)
                if distance <= 0:
                    continue
                drop = Projectile(
                    self.x,
                    self.y,
                    dx / distance,
                    dy / distance,
                    3.2,
                    (225, 135, 55),
                    14,
                    "CARAMEL",
                    fx_rng=self.fx_rng,
                )
                drop.is_caramel_bomb = True
                drop.life = 180
                projs.append(drop)

        return projs

    def release_inferno_blast(self):
        """Release the charged inferno blast as soon as the timer completes."""
        if self.name != "FIRE" or not self.inferno_pending:
            return []
        self.inferno_pending = False
        projs = []
        for i in range(16):
            angle = i * math.pi / 8
            projs.append(Projectile(
                self.x, self.y, math.cos(angle), math.sin(angle),
                8.0, (255, 50, 0), 12, "FIRE",
                fx_rng=self.fx_rng))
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
            target = self.rng.choice(alive_kernels)
            dx = target.x - self.x
            dy = target.y - self.y
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > 0:
                projs.append(Projectile(
                    self.x, self.y, dx/dist, dy/dist,
                    et["proj_speed"], et["proj_color"], et["proj_size"],
                    self.name, fx_rng=self.fx_rng))
        elif self.name == "SALT":
            # A readable crystal spread keeps Salt's identity without walling off the arena.
            target = self.rng.choice(alive_kernels)
            base_angle = math.atan2(target.y - self.y, target.x - self.x)
            for offset in et.get(
                "spread_offsets",
                (-0.30, -0.15, 0, 0.15, 0.30),
            ):
                angle = base_angle + offset
                projs.append(Projectile(
                    self.x, self.y, math.cos(angle), math.sin(angle),
                    et["proj_speed"], et["proj_color"], et["proj_size"],
                    self.name, fx_rng=self.fx_rng))
        elif self.name == "FIRE":
            # Normal ring of fire
            for i in range(8):
                angle = i * math.pi / 4 + self.anim_frame * 0.02
                projs.append(Projectile(
                    self.x, self.y, math.cos(angle), math.sin(angle),
                    et["proj_speed"], et["proj_color"], et["proj_size"],
                    self.name, fx_rng=self.fx_rng))
        elif self.name == "MICROWAVE":
            # Slow expanding wave — 12 projectiles in all directions
            for i in range(12):
                angle = i * math.pi / 6
                projs.append(Projectile(
                    self.x, self.y, math.cos(angle), math.sin(angle),
                    et["proj_speed"], et["proj_color"], et["proj_size"],
                    self.name, fx_rng=self.fx_rng))
        elif self.name == "CARAMEL":
            target = self.rng.choice(alive_kernels)
            base_angle = math.atan2(
                target.y - self.y, target.x - self.x)
            sway = math.sin(self.anim_frame * 0.05) * 0.12
            for offset in (-0.24, 0, 0.24):
                angle = base_angle + offset + sway
                projs.append(Projectile(
                    self.x,
                    self.y,
                    math.cos(angle),
                    math.sin(angle),
                    et["proj_speed"],
                    et["proj_color"],
                    et["proj_size"],
                    self.name,
                    fx_rng=self.fx_rng,
                ))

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
                    kernel.x += self.rng.uniform(-0.5, 0.5)
                    kernel.y += self.rng.uniform(-0.5, 0.5)

            # SALT RINGS — damage kernels touching the ring edge
            for sr in self.salt_rings:
                dist = math.sqrt((kernel.x - sr["x"])**2 + (kernel.y - sr["y"])**2)
                ring_r = sr["radius"]
                if abs(dist - ring_r) < sr.get("edge_width", 12):
                    # Push toward center
                    push_dx = sr["x"] - kernel.x
                    push_dy = sr["y"] - kernel.y
                    push_dist = math.sqrt(push_dx**2 + push_dy**2)
                    if push_dist > 0:
                        push = sr.get("push", 1.5)
                        kernel.x += (push_dx / push_dist) * push
                        kernel.y += (push_dy / push_dist) * push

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

            if self.name == "CARAMEL":
                for pool in self.caramel_pools:
                    distance = math.sqrt(
                        (kernel.x - pool["x"]) ** 2
                        + (kernel.y - pool["y"]) ** 2
                    )
                    if distance < pool["radius"]:
                        kernel.sticky_timer = max(kernel.sticky_timer, 12)

    def draw(self, surface, frame, reduced_flash=False):
        if not self.alive or self.activation_delay > 0:
            return
        x, y = int(self.x), int(self.y)
        s = self.size

        # Warning flash before firing (bigger, more dramatic)
        if self.warning_flash > 0 and not reduced_flash:
            self.warning_flash -= 1
            glow_r = s + 25 + (8 - self.warning_flash) * 3
            glow_surf = pygame.Surface((glow_r*2, glow_r*2), pygame.SRCALPHA)
            flash_alpha = int(100 * (self.warning_flash / 8.0))
            pygame.draw.circle(glow_surf, (*self.type["color"][:3], flash_alpha), (glow_r, glow_r), glow_r)
            surface.blit(glow_surf, (x - glow_r, y - glow_r))
            # Exclamation marks around
            font = get_font(20)
            for i in range(4):
                a = i * math.pi / 2 + self.anim_frame * 0.1
                ex = x + int(math.cos(a) * (s + 30))
                ey = y + int(math.sin(a) * (s + 30))
                warn_s = font.render("!", True, (255, 50, 50))
                surface.blit(warn_s, (ex - 3, ey - 8))

        # Pulsing menacing aura (double-layer)
        pulse = abs(math.sin(self.anim_frame * 0.06)) * 10
        aura_r = s + int(pulse) + 8
        aura_surf = cached_circle(
            aura_r, (*self.type["color"][:3], 25))
        surface.blit(aura_surf, (x - aura_r - 2, y - aura_r - 2))

        # Shadow
        shadow_w = s * 2 + 8
        shadow_surf = cached_ellipse(shadow_w, 10, (0, 0, 0, 35))
        surface.blit(shadow_surf, (x - shadow_w//2, y + s + 5))

        # Draw enemy based on type
        color = self.type["color"]
        if self.hit_flash > 0 and not reduced_flash:
            color = tuple(min(255, channel + 100) for channel in color)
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
                px = x + shake_x + self.fx_rng.randint(-s//2, s//2)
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

        elif self.name == "CARAMEL":
            wobble = int(math.sin(self.anim_frame * 0.09) * 3)
            pygame.draw.ellipse(
                surface,
                (115, 60, 25),
                (x - s, y - s + wobble, s * 2, s * 2),
            )
            pygame.draw.ellipse(
                surface,
                color,
                (x - s + 4, y - s + 4 + wobble, s * 2 - 8, s * 2 - 8),
            )
            pygame.draw.arc(
                surface,
                (255, 220, 145),
                (x - s // 2, y - s // 2 + wobble, s, s),
                math.pi,
                math.tau,
                4,
            )
            for index in range(3):
                drip_x = x - s // 2 + index * s // 2
                drip = 8 + int(abs(math.sin(
                    self.anim_frame * 0.06 + index)) * 12)
                pygame.draw.ellipse(
                    surface,
                    (170, 85, 30),
                    (drip_x - 4, y + s // 2, 8, drip),
                )
            crown_y = y - s - 8 + wobble
            pygame.draw.polygon(
                surface,
                (255, 205, 70),
                [
                    (x - 18, crown_y + 12),
                    (x - 14, crown_y),
                    (x - 4, crown_y + 8),
                    (x, crown_y - 4),
                    (x + 6, crown_y + 8),
                    (x + 16, crown_y),
                    (x + 18, crown_y + 12),
                ],
            )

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
        font = get_font(24)
        name_text = font.render(self.name, True, self.type["color"])
        # Text shadow
        shadow_text = font.render(self.name, True, (0, 0, 0))
        surface.blit(shadow_text, (x - shadow_text.get_width()//2 + 1, y - s - 21))
        surface.blit(name_text, (x - name_text.get_width()//2, y - s - 22))
        # Current combat phase
        warn_font = get_font(16)
        warn_pulse = abs(math.sin(self.anim_frame * 0.08))
        warn_color = (255, int(180 + warn_pulse * 60), 80)
        warn = warn_font.render(f"PHASE {self.phase}", True, warn_color)
        surface.blit(warn, (x - warn.get_width()//2, y - s - 8))


class BossMinion:
    TELEGRAPH_FRAMES = 45
    ATTACK_WARNING_FRAMES = 24
    MAX_LIFE = 12 * FPS

    def __init__(self, boss_name, x, y, arena_rect, rng=None, fx_rng=None):
        self.rng = rng or random.Random()
        self.fx_rng = fx_rng or random.Random()
        self.owner_name = boss_name
        self.type = BOSS_MINION_TYPES[boss_name]
        self.name = self.type["name"]
        self.style = self.type["style"]
        self.color = self.type["color"]
        self.x = x
        self.y = y
        self.arena = arena_rect
        self.max_hp = self.type["hp"]
        self.hp = self.max_hp
        self.size = self.type["size"]
        self.speed = self.type["speed"]
        self.attack_rate = self.type["attack_rate"]
        self.activation_delay = self.TELEGRAPH_FRAMES
        self.attack_timer = self.attack_rate // 2
        self.attack_warning = 0
        self.life = self.MAX_LIFE
        self.alive = True
        self.anim_frame = 0
        self.direction = self.rng.uniform(0, math.tau)

    def take_damage(self, amount):
        if not self.alive or self.activation_delay > 0 or amount <= 0:
            return False
        self.hp = max(0, self.hp - amount)
        if self.hp == 0:
            self.alive = False
            return True
        return False

    def _target(self, kernels):
        living = [kernel for kernel in kernels if kernel.alive]
        if not living:
            return None
        return min(
            living,
            key=lambda kernel: (
                (kernel.x - self.x) ** 2 + (kernel.y - self.y) ** 2
            ),
        )

    def _aimed(self, target, speed, size, angle_offset=0):
        angle = math.atan2(target.y - self.y, target.x - self.x)
        angle += angle_offset
        return Projectile(
            self.x,
            self.y,
            math.cos(angle),
            math.sin(angle),
            speed,
            self.color,
            size,
            self.owner_name,
            fx_rng=self.fx_rng,
        )

    def _fire(self, target):
        if self.style == "lob":
            projectile = self._aimed(target, 3.4, 7)
            projectile.life = 150
            return [projectile]
        if self.style == "spread":
            return [
                self._aimed(target, 5.4, 4, offset)
                for offset in (-0.16, 0, 0.16)
            ]
        if self.style == "radial":
            return [
                Projectile(
                    self.x,
                    self.y,
                    math.cos(index * math.tau / 6),
                    math.sin(index * math.tau / 6),
                    4.4,
                    self.color,
                    5,
                    self.owner_name,
                    fx_rng=self.fx_rng,
                )
                for index in range(6)
            ]
        if self.style == "cross":
            rotation = self.anim_frame * 0.04
            return [
                Projectile(
                    self.x,
                    self.y,
                    math.cos(rotation + index * math.pi / 2),
                    math.sin(rotation + index * math.pi / 2),
                    3.8,
                    self.color,
                    6,
                    self.owner_name,
                    fx_rng=self.fx_rng,
                )
                for index in range(4)
            ]
        return [
            self._aimed(target, 5.0, 6, offset)
            for offset in (-0.28, -0.14, 0, 0.14, 0.28)
        ]

    def update(self, kernels):
        if not self.alive:
            return []
        self.anim_frame += 1
        self.life -= 1
        if self.life <= 0:
            self.alive = False
            return []
        if self.activation_delay > 0:
            self.activation_delay -= 1
            return []

        target = self._target(kernels)
        if not target:
            return []
        angle = math.atan2(target.y - self.y, target.x - self.x)
        if self.style in ("lob", "fan"):
            self.x += math.cos(angle) * self.speed
            self.y += math.sin(angle) * self.speed
        elif self.style == "spread":
            self.x += math.cos(angle + math.pi / 2) * self.speed
            self.y += math.sin(angle + math.pi / 2) * self.speed
        elif self.style == "radial":
            self.x += math.cos(self.anim_frame * 0.04) * self.speed
            self.y += math.sin(self.anim_frame * 0.04) * self.speed
        else:
            self.x += math.cos(self.anim_frame * 0.06) * self.speed
            self.y += math.sin(self.anim_frame * 0.05) * self.speed

        margin = self.size + 5
        self.x = max(
            self.arena[0] + margin,
            min(self.arena[0] + self.arena[2] - margin, self.x),
        )
        self.y = max(
            self.arena[1] + margin,
            min(self.arena[1] + self.arena[3] - margin, self.y),
        )

        if self.attack_warning > 0:
            self.attack_warning -= 1
            if self.attack_warning == 0:
                self.attack_timer = self.attack_rate
                return self._fire(target)
            return []
        self.attack_timer -= 1
        if self.attack_timer <= 0:
            self.attack_warning = self.ATTACK_WARNING_FRAMES
        return []

    def draw(self, surface, reduced_flash=False):
        if not self.alive:
            return
        x, y = int(self.x), int(self.y)
        if self.activation_delay > 0:
            progress = 1 - self.activation_delay / self.TELEGRAPH_FRAMES
            radius = int(10 + progress * 22)
            pygame.draw.circle(surface, self.color, (x, y), radius, 2)
            label = get_font(14).render(
                f"{self.name} INCOMING", True, self.color)
            surface.blit(
                label,
                (x - label.get_width() // 2, y - radius - 18),
            )
            return

        pulse = int(abs(math.sin(self.anim_frame * 0.1)) * 3)
        if self.style == "lob":
            pygame.draw.ellipse(
                surface, self.color,
                (x - self.size, y - self.size // 2,
                 self.size * 2, self.size + pulse))
        elif self.style == "spread":
            points = [
                (x, y - self.size - pulse),
                (x + self.size, y + self.size),
                (x - self.size, y + self.size),
            ]
            pygame.draw.polygon(surface, self.color, points)
        elif self.style == "radial":
            pygame.draw.circle(
                surface, self.color, (x, y), self.size + pulse)
            for index in range(4):
                angle = self.anim_frame * 0.08 + index * math.pi / 2
                pygame.draw.circle(
                    surface,
                    (255, 220, 90),
                    (
                        x + int(math.cos(angle) * (self.size + 5)),
                        y + int(math.sin(angle) * (self.size + 5)),
                    ),
                    2,
                )
        elif self.style == "cross":
            pygame.draw.rect(
                surface, self.color,
                (x - self.size, y - 4, self.size * 2, 8),
                border_radius=4,
            )
            pygame.draw.rect(
                surface, self.color,
                (x - 4, y - self.size, 8, self.size * 2),
                border_radius=4,
            )
        else:
            pygame.draw.circle(
                surface, (120, 62, 25), (x, y), self.size + pulse)
            pygame.draw.circle(
                surface, self.color, (x, y), self.size - 3)
            pygame.draw.polygon(
                surface, (255, 210, 80),
                [(x - 8, y - self.size), (x, y - self.size - 8),
                 (x + 8, y - self.size)],
            )

        if self.attack_warning > 0 and not reduced_flash:
            pygame.draw.circle(
                surface, (255, 70, 60),
                (x, y), self.size + 10, 2)
            warning = get_font(16).render("!", True, (255, 80, 70))
            surface.blit(
                warning,
                (x - warning.get_width() // 2, y - self.size - 18),
            )
        hp_width = self.size * 2
        pygame.draw.rect(
            surface, (50, 20, 20),
            (x - self.size, y + self.size + 5, hp_width, 4))
        pygame.draw.rect(
            surface, self.color,
            (
                x - self.size,
                y + self.size + 5,
                int(hp_width * self.hp / self.max_hp),
                4,
            ),
        )


# ============================================================
# MAIN GAME CLASS
# ============================================================
class PopcornGame:
    def __init__(self, profile_path=None, seed=None):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("POPCORN - Battle Royale!")
        self.clock = pygame.time.Clock()
        self.runtime = RuntimeContext(seed)
        self.game_rng = self.runtime.game_rng
        self.fx_rng = self.runtime.fx_rng
        self.render_cache = RenderCache()
        self.projectile_grid = ProjectileGrid()
        self.profile_store = ProfileStore(profile_path)
        self.profile = self.profile_store.load()
        self.music = MusicGenerator()
        settings = self.profile["settings"]
        self.audio = AudioManager(
            self.music,
            settings["music_volume"],
            settings["sfx_volume"],
        )
        self.current_music = None
        self.current_music_name = None
        self.music_cache = self.audio.music_cache
        self.font_large = self.render_cache.font(72)
        self.font_med = self.render_cache.font(40)
        self.font_small = self.render_cache.font(28)
        self.font_tiny = self.render_cache.font(20)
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
        self.player_fire_timer = 0
        self.defeat_reason = "popped"
        self.screen_shake = 0
        self.shake_intensity = 0

        # Menu
        self.menu_sel = 0
        self.type_sel = 0
        self.mode_sel = 0  # Game mode selection
        self.settings_sel = 0
        self.controller_dpad = (0, 0)

        # Game modes
        self.game_mode = "classic"
        self.endless_round = 0
        self.endless_time = 0
        self.enemies = []  # for multi-boss modes
        self.minions = []
        self.minion_fire_timer = 0

        # Scores
        self.rounds_won = 0
        self.total_pops = 0
        self.run_id = None
        self.reward_summary = None
        self.bosses_defeated = []
        self.minions_defeated = 0

        self.play_music("menu")

    def play_music(self, which):
        self.current_music = self.audio.play_music(which)
        self.current_music_name = which

    def play_sfx(self, which):
        return self.audio.play_sfx(which)

    def setup_round(self):
        """Set up a new round based on game mode."""
        self.kernels = []
        self.projectiles = []
        self.particles = []
        self.shockwaves = []
        self.kill_feed = []
        self._danger_music_active = False
        self.enemies = []
        self.minions = []
        self.player_fire_timer = 0
        self.minion_fire_timer = 0
        self.defeat_reason = "popped"

        # Player kernel
        px = self.arena[0] + self.game_rng.randint(50, self.arena[2] - 50)
        py = self.arena[1] + self.game_rng.randint(50, self.arena[3] - 50)
        player = Kernel(
            px, py, "YOU", self.player_type, is_player=True,
            rng=self.game_rng, fx_rng=self.fx_rng)
        self.kernels.append(player)

        if self.game_mode == "classic":
            # 20 AI + 1 boss per round
            num_ai = 20
            names = self.game_rng.sample(AI_NAMES, num_ai)
            for i in range(num_ai):
                kx = self.arena[0] + self.game_rng.randint(50, self.arena[2] - 50)
                ky = self.arena[1] + self.game_rng.randint(50, self.arena[3] - 50)
                ai = Kernel(
                    kx, ky, names[i], self.game_rng.randint(0, 2),
                    rng=self.game_rng, fx_rng=self.fx_rng)
                self.kernels.append(ai)
            enemy_type = ROUND_ENEMIES[self.round_num % BOSS_COUNT]
            self.enemy = RoundEnemy(
                enemy_type,
                self.arena,
                hp_scale=1.0 + self.round_num * 0.05,
                rng=self.game_rng, fx_rng=self.fx_rng)
            self.round_timer = ROUND_TIME

        elif self.game_mode == "blitz":
            # 20 AI + every boss, staggered to preserve readability.
            num_ai = 20
            names = self.game_rng.sample(AI_NAMES, num_ai)
            for i in range(num_ai):
                kx = self.arena[0] + self.game_rng.randint(50, self.arena[2] - 50)
                ky = self.arena[1] + self.game_rng.randint(50, self.arena[3] - 50)
                ai = Kernel(
                    kx, ky, names[i], self.game_rng.randint(0, 2),
                    rng=self.game_rng, fx_rng=self.fx_rng)
                self.kernels.append(ai)
            # All 4 enemies!
            for index, et in enumerate(ROUND_ENEMIES):
                self.enemies.append(RoundEnemy(
                    et, self.arena, hp_scale=1.0 / BOSS_COUNT,
                    activation_delay=index * 7 * FPS,
                    rng=self.game_rng, fx_rng=self.fx_rng))
            self.enemy = self.enemies[0]  # primary for drawing/zones
            self.round_timer = 75 * FPS

        elif self.game_mode == "endless":
            # 15 AI, 1 boss, gets harder each round
            num_ai = min(20, 10 + self.endless_round * 2)
            names = self.game_rng.sample(AI_NAMES, min(num_ai, 20))
            for i in range(num_ai):
                kx = self.arena[0] + self.game_rng.randint(50, self.arena[2] - 50)
                ky = self.arena[1] + self.game_rng.randint(50, self.arena[3] - 50)
                ai = Kernel(
                    kx, ky, names[i % 20], self.game_rng.randint(0, 2),
                    rng=self.game_rng, fx_rng=self.fx_rng)
                # AI gets tougher each round
                ai.speed += self.endless_round * 0.2
                self.kernels.append(ai)
            enemy_type = ROUND_ENEMIES[self.endless_round % BOSS_COUNT]
            self.enemy = RoundEnemy(
                enemy_type, self.arena,
                hp_scale=0.7 + self.endless_round * 0.15,
                rng=self.game_rng, fx_rng=self.fx_rng)
            # Boss gets faster each round
            self.enemy.speed += self.endless_round * 0.3
            self.enemy.fire_rate = max(15, self.enemy.fire_rate - self.endless_round * 3)
            self.enemy.base_speed = self.enemy.speed
            self.enemy.base_fire_rate = self.enemy.fire_rate
            self.round_timer = 90 * FPS

        elif self.game_mode == "duos":
            # 10 AI + 2 bosses, smaller feeling (tighter)
            num_ai = 10
            names = self.game_rng.sample(AI_NAMES, num_ai)
            for i in range(num_ai):
                kx = self.arena[0] + self.game_rng.randint(80, self.arena[2] - 80)
                ky = self.arena[1] + self.game_rng.randint(80, self.arena[3] - 80)
                ai = Kernel(
                    kx, ky, names[i], self.game_rng.randint(0, 2),
                    rng=self.game_rng, fx_rng=self.fx_rng)
                self.kernels.append(ai)
            # 2 bosses
            idx1 = self.round_num % BOSS_COUNT
            idx2 = (self.round_num + 1) % BOSS_COUNT
            self.enemies = [
                RoundEnemy(
                    ROUND_ENEMIES[idx1], self.arena, hp_scale=0.45,
                    rng=self.game_rng, fx_rng=self.fx_rng),
                RoundEnemy(
                    ROUND_ENEMIES[idx2], self.arena, hp_scale=0.45,
                    rng=self.game_rng, fx_rng=self.fx_rng)
            ]
            self.enemy = self.enemies[0]
            self.round_timer = 90 * FPS

        elif self.game_mode == "boss_rush":
            # Just you vs the boss! No AI kernels.
            enemy_type = ROUND_ENEMIES[self.round_num % BOSS_COUNT]
            self.enemy = RoundEnemy(
                enemy_type, self.arena, hp_scale=0.9,
                rng=self.game_rng, fx_rng=self.fx_rng)
            # Boss is faster and fires more in boss rush
            self.enemy.speed *= 1.3
            self.enemy.fire_rate = max(10, self.enemy.fire_rate - 10)
            self.enemy.base_speed = self.enemy.speed
            self.enemy.base_fire_rate = self.enemy.fire_rate
            self.round_timer = 75 * FPS
            # Give player extra HP in boss rush
            player.hp = 5
            player.max_hp = 5

        elif self.game_mode == "caramel_showdown":
            names = self.game_rng.sample(
                AI_NAMES,
                CARAMEL_SHOWDOWN_AI_COUNT,
            )
            for name in names:
                kx = self.arena[0] + self.game_rng.randint(
                    80,
                    self.arena[2] - 80,
                )
                ky = self.arena[1] + self.game_rng.randint(
                    80,
                    self.arena[3] - 80,
                )
                self.kernels.append(Kernel(
                    kx,
                    ky,
                    name,
                    self.game_rng.randint(0, 2),
                    rng=self.game_rng,
                    fx_rng=self.fx_rng,
                ))
            self.enemy = RoundEnemy(
                ROUND_ENEMIES[-1],
                self.arena,
                hp_scale=1.0,
                rng=self.game_rng,
                fx_rng=self.fx_rng,
            )
            self.round_timer = ROUND_SECONDS["caramel_showdown"] * FPS
            player.hp = CARAMEL_SHOWDOWN_PLAYER_HP
            player.max_hp = CARAMEL_SHOWDOWN_PLAYER_HP

        self.countdown = OPENING_COUNTDOWN_FRAMES
        self.state = "playing"
        self.play_music("battle")

    def run(self):
        try:
            while True:
                real_dt = self.clock.tick(FPS) / 1000.0

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        pygame.quit()
                        return
                    self.handle_event(event)

                for _ in range(self.runtime.advance(real_dt)):
                    self.frame += 1
                    self.update()
                self.draw()
                pygame.display.flip()
        except Exception as exc:
            write_crash_log(exc)
            pygame.quit()
            raise

    def handle_event(self, event):
        if event.type == pygame.JOYHATMOTION:
            self.controller_dpad = event.value
        elif event.type == pygame.JOYDEVICEREMOVED:
            self.controller_dpad = (0, 0)
        action = action_for_event(event)
        if action:
            self.handle_action(action)

    def handle_action(self, action):
        if self.state == "playing" and action == Action.CONFIRM:
            action = Action.ABILITY
        key_by_action = {
            Action.UP: pygame.K_UP,
            Action.DOWN: pygame.K_DOWN,
            Action.LEFT: pygame.K_LEFT,
            Action.RIGHT: pygame.K_RIGHT,
            Action.CONFIRM: pygame.K_RETURN,
            Action.BACK: pygame.K_ESCAPE,
            Action.ABILITY: pygame.K_SPACE,
            Action.PAUSE: pygame.K_p,
            Action.RETRY: pygame.K_r,
            Action.QUIT_RUN: pygame.K_q,
        }
        self.handle_keydown(key_by_action[action])

    def flashes_reduced(self):
        return self.profile["settings"]["reduced_flash"]

    def handle_keydown(self, key):
        if self.state == "menu":
            if key == pygame.K_UP:
                self.menu_sel = (self.menu_sel - 1) % 4
                self.play_sfx("ui")
            elif key == pygame.K_DOWN:
                self.menu_sel = (self.menu_sel + 1) % 4
                self.play_sfx("ui")
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.menu_sel == 0:
                    self.state = "mode_select"
                elif self.menu_sel == 1:
                    self.state = "how_to_play"
                elif self.menu_sel == 2:
                    self.state = "settings"
                elif self.menu_sel == 3:
                    pygame.quit()
                    sys.exit()

        elif self.state == "mode_select":
            if key == pygame.K_UP:
                self.mode_sel = (self.mode_sel - 1) % len(GAME_MODE_OPTIONS)
            elif key == pygame.K_DOWN:
                self.mode_sel = (self.mode_sel + 1) % len(GAME_MODE_OPTIONS)
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self.game_mode = GAME_MODE_OPTIONS[self.mode_sel]["key"]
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
                self.run_id = uuid.uuid4().hex
                self.reward_summary = None
                self.bosses_defeated = []
                self.minions_defeated = 0
                self.state = "round_intro"
            elif key == pygame.K_ESCAPE:
                self.state = "mode_select"

        elif self.state == "playing":
            if key == pygame.K_SPACE:
                # Use ability
                player = self.get_player()
                if player and player.alive:
                    if player.use_ability():
                        self.play_sfx("ability")
            elif key in (pygame.K_ESCAPE, pygame.K_p):
                self.state = "paused"

        elif self.state == "paused":
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_p):
                self.state = "playing"
            elif key in (pygame.K_q, pygame.K_BACKSPACE):
                self.state = "menu"
                self.play_music("menu")

        elif self.state == "how_to_play":
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.state = "menu"

        elif self.state == "settings":
            if key == pygame.K_UP:
                self.settings_sel = (self.settings_sel - 1) % 6
            elif key == pygame.K_DOWN:
                self.settings_sel = (self.settings_sel + 1) % 6
            elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_SPACE):
                self.change_setting(
                    self.settings_sel,
                    1 if key in (pygame.K_RIGHT, pygame.K_RETURN, pygame.K_SPACE) else -1,
                )
            elif key == pygame.K_ESCAPE:
                self.state = "menu"

        elif self.state == "round_intro":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.setup_round()

        elif self.state in ("round_end", "game_over", "victory"):
            if key == pygame.K_r:
                self.restart_run()
            elif key in (pygame.K_q, pygame.K_BACKSPACE):
                self.state = "menu"
                self.play_music("menu")
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.state == "round_end":
                    self.round_num += 1
                    if (
                        self.game_mode == "classic"
                        and self.round_num >= BOSS_COUNT
                    ):
                        self.state = "victory"
                        self._award_current_run(True)
                        self.play_music("victory")
                    elif self.game_mode in ("blitz", "caramel_showdown"):
                        self.state = "victory"
                        self._award_current_run(True)
                        self.play_music("victory")
                    elif self.game_mode == "endless":
                        # Next round immediately
                        self.endless_round += 1
                        self.state = "round_intro"
                    elif (
                        self.game_mode == "duos"
                        and self.round_num >= BOSS_COUNT
                    ):
                        self.state = "victory"
                        self._award_current_run(True)
                        self.play_music("victory")
                    elif (
                        self.game_mode == "boss_rush"
                        and self.round_num >= BOSS_COUNT
                    ):
                        self.state = "victory"
                        self._award_current_run(True)
                        self.play_music("victory")
                    else:
                        self.state = "round_intro"
                else:
                    self.state = "menu"
                    self.play_music("menu")

    def change_setting(self, index, direction):
        names = (
            "music_volume",
            "sfx_volume",
            "reduced_flash",
            "reduced_shake",
            "high_contrast",
        )
        if index == 5:
            self.state = "menu"
            return
        name = names[index]
        value = self.profile["settings"][name]
        if isinstance(value, bool):
            value = not value
        else:
            value = round(max(0.0, min(1.0, value + direction * 0.1)), 1)
        self.profile_store.update_setting(name, value)
        self.audio.set_volumes(
            self.profile["settings"]["music_volume"],
            self.profile["settings"]["sfx_volume"],
        )
        self.play_sfx("ui")

    def restart_run(self):
        self.round_num = 0
        self.rounds_won = 0
        self.total_pops = 0
        self.endless_round = 0
        self.endless_time = 0
        self.run_id = uuid.uuid4().hex
        self.reward_summary = None
        self.bosses_defeated = []
        self.minions_defeated = 0
        self.state = "round_intro"

    def _award_current_run(self, won):
        if not self.run_id:
            return None
        self.reward_summary = self.profile_store.award_run(
            self.run_id,
            self.game_mode,
            won,
            self.rounds_won,
            self.total_pops,
            self.endless_round,
            self.bosses_defeated,
            self.minions_defeated,
        ) or self.reward_summary
        return self.reward_summary

    def get_player(self):
        for k in self.kernels:
            if k.is_player:
                return k
        return None

    def get_living_enemies(self):
        enemies = self.enemies if self.enemies else ([self.enemy] if self.enemy else [])
        return [enemy for enemy in enemies if enemy.alive]

    def get_active_enemies(self):
        return [
            enemy for enemy in self.get_living_enemies()
            if enemy.activation_delay <= 0
        ]

    def get_current_enemy_type(self):
        if self.game_mode == "caramel_showdown":
            return ROUND_ENEMIES[-1]
        index = self.endless_round if self.game_mode == "endless" else self.round_num
        return ROUND_ENEMIES[index % BOSS_COUNT]

    def fire_player_projectile(self, player, target=None, color=None):
        living_enemies = self.get_active_enemies()
        if not player or not player.alive:
            return None

        if target is None:
            if not living_enemies:
                return None
            target = min(
                living_enemies,
                key=lambda enemy: (
                    (enemy.x - player.x) ** 2
                    + (enemy.y - player.y) ** 2
                ),
            )
        dx = target.x - player.x
        dy = target.y - player.y
        distance = math.sqrt(dx * dx + dy * dy)
        if distance <= 0:
            return None

        projectile = Projectile(
            player.x, player.y,
            dx / distance, dy / distance,
            PLAYER_PROJECTILE_SPEED,
            color or (255, 245, 140),
            5,
            "PLAYER",
            owner="player",
            damage=PLAYER_PROJECTILE_DAMAGE,
            fx_rng=self.fx_rng,
        )
        projectile.target = target
        projectile.life = 120
        self.projectiles.append(projectile)
        return projectile

    def _spawn_boss_minion(self, enemy):
        active_count = sum(minion.alive for minion in self.minions)
        if active_count >= MAX_BOSS_MINIONS or enemy.minions_spawned >= 2:
            return None
        angle = self.game_rng.uniform(0, math.tau)
        radius = enemy.size + 55
        x = max(
            self.arena[0] + 30,
            min(
                self.arena[0] + self.arena[2] - 30,
                enemy.x + math.cos(angle) * radius,
            ),
        )
        y = max(
            self.arena[1] + 30,
            min(
                self.arena[1] + self.arena[3] - 30,
                enemy.y + math.sin(angle) * radius,
            ),
        )
        minion = BossMinion(
            enemy.name,
            x,
            y,
            self.arena,
            rng=self.game_rng,
            fx_rng=self.fx_rng,
        )
        self.minions.append(minion)
        enemy.minions_spawned += 1
        return minion

    def _handle_minion_defeat(self, minion):
        self.minions_defeated += 1
        player = self.get_player()
        if player:
            player.ability_cooldown = max(
                0, player.ability_cooldown - FPS // 2)
        self.shockwaves.append({
            "x": minion.x,
            "y": minion.y,
            "radius": 5,
            "max_radius": 55,
            "color": minion.color,
            "alpha": 180,
        })
        for _ in range(10):
            self.particles.append({
                "x": minion.x,
                "y": minion.y,
                "dx": self.fx_rng.uniform(-3, 3),
                "dy": self.fx_rng.uniform(-3, 3),
                "life": 24,
                "color": minion.color,
                "size": 3,
            })
        self.play_sfx("pop")

    def _handle_enemy_defeat(self, enemy):
        self.bosses_defeated.append(enemy.name)
        enemy.clear_hazards()
        for minion in self.minions:
            if minion.owner_name == enemy.name:
                minion.alive = False
        self.screen_shake = 18
        self.shake_intensity = 10
        self._ability_announce = {
            "text": f"{enemy.name} DEFEATED!",
            "timer": 120,
            "color": enemy.type["color"],
        }
        for _ in range(32):
            angle = self.fx_rng.uniform(0, math.pi * 2)
            speed = self.fx_rng.uniform(2.0, 7.0)
            self.particles.append({
                "x": enemy.x,
                "y": enemy.y,
                "dx": math.cos(angle) * speed,
                "dy": math.sin(angle) * speed,
                "life": 45 + self.fx_rng.randint(0, 20),
                "color": enemy.type["color"],
                "size": self.fx_rng.randint(3, 7),
            })
        self.shockwaves.append({
            "x": enemy.x,
            "y": enemy.y,
            "radius": 8,
            "max_radius": 130,
            "color": enemy.type["color"],
            "alpha": 240,
        })

    def _handle_enemy_phase_change(self, enemy):
        phase = enemy.phase_changed
        enemy.phase_changed = None
        if not phase:
            return
        self._ability_announce = {
            "text": f"{enemy.name} PHASE {phase}!",
            "timer": 105,
            "color": enemy.type["color"],
        }
        self.screen_shake = 8
        self.shake_intensity = 5
        self.shockwaves.append({
            "x": enemy.x,
            "y": enemy.y,
            "radius": 8,
            "max_radius": 90,
            "color": enemy.type["color"],
            "alpha": 190,
        })
        player = self.get_player()
        if player:
            player.ability_cooldown = max(0, player.ability_cooldown - FPS)
        self._spawn_boss_minion(enemy)
        self.play_sfx("ability")

    def _complete_round(self):
        self.minions = []
        self.rounds_won += 1
        terminal_modes = {
            "classic",
            "blitz",
            "duos",
            "boss_rush",
            "caramel_showdown",
        }
        if (
            self.game_mode in terminal_modes
            and (
                self.game_mode in ("blitz", "caramel_showdown")
                or self.rounds_won >= BOSS_COUNT
            )
        ):
            self._award_current_run(True)
        self.state = "round_end"
        self._danger_music_active = False
        self.play_music("victory")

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
            dpad_x, dpad_y = self.controller_dpad
            if dpad_x:
                dx = dpad_x
            if dpad_y:
                dy = -dpad_y
            if pygame.joystick.get_count() > 0:
                joystick = pygame.joystick.Joystick(0)
                joy_x = joystick.get_axis(0)
                joy_y = joystick.get_axis(1)
                if abs(joy_x) > 0.2:
                    dx = joy_x
                if abs(joy_y) > 0.2:
                    dy = joy_y

            if dx != 0 or dy != 0:
                dist = math.sqrt(dx*dx + dy*dy)
                speed = player.speed * (
                    0.55 if player.sticky_timer > 0 else 1.0)
                player.x += (dx / dist) * speed
                player.y += (dy / dist) * speed
                player.direction = math.atan2(dy, dx)

        # Automatic player fire keeps combat accessible while movement stays primary.
        if player and player.alive:
            if self.player_fire_timer <= 0:
                if self.fire_player_projectile(player):
                    self.player_fire_timer = PLAYER_FIRE_RATE
                    self.play_sfx("shot")
            else:
                self.player_fire_timer -= 1
            active_minions = [
                minion for minion in self.minions
                if minion.alive and minion.activation_delay <= 0
            ]
            if self.minion_fire_timer <= 0 and active_minions:
                target = min(
                    active_minions,
                    key=lambda minion: (
                        (minion.x - player.x) ** 2
                        + (minion.y - player.y) ** 2
                    ),
                )
                if self.fire_player_projectile(
                    player, target=target, color=(255, 210, 110)
                ):
                    self.minion_fire_timer = FPS
            elif self.minion_fire_timer > 0:
                self.minion_fire_timer -= 1

        # Update all kernels (use nearest enemy for AI flee logic)
        all_enemies = self.get_active_enemies()
        self.projectile_grid.rebuild(self.projectiles)
        for kernel in self.kernels:
            if all_enemies:
                nearest_enemy = min(
                    all_enemies,
                    key=lambda enemy: (
                        (enemy.x - kernel.x) ** 2
                        + (enemy.y - kernel.y) ** 2
                    ),
                )
                enemy_x, enemy_y = nearest_enemy.x, nearest_enemy.y
            else:
                enemy_x, enemy_y = 0, 0
            kernel.update(
                self.arena, self.projectile_grid,
                enemy_x, enemy_y, self.kernels)

        # Update enemy/enemies
        all_enemies = self.get_living_enemies()
        for enemy in all_enemies:
            activation_delay = enemy.activation_delay
            enemy.update()
            if activation_delay > 0 and enemy.activation_delay == 0:
                self._ability_announce = {
                    "text": f"{enemy.name} JOINS THE BLITZ!",
                    "timer": 120,
                    "color": enemy.type["color"],
                }
            if enemy.activation_delay > 0:
                continue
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

        for minion in self.minions:
            self.projectiles.extend(minion.update(self.kernels))
        self.minions = [minion for minion in self.minions if minion.alive]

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
                elif getattr(p, "is_caramel_bomb", False):
                    self._detonate_caramel_bomb(p)
                self.projectiles.remove(p)
                continue

            if p.owner == "player":
                hit_minion = False
                for minion in self.minions:
                    if not minion.alive or minion.activation_delay > 0:
                        continue
                    distance_sq = (
                        (p.x - minion.x) ** 2 + (p.y - minion.y) ** 2
                    )
                    if distance_sq < (minion.size + p.size) ** 2:
                        if minion.take_damage(p.damage):
                            self._handle_minion_defeat(minion)
                        else:
                            self.play_sfx("hit")
                        if p in self.projectiles:
                            self.projectiles.remove(p)
                        hit_minion = True
                        break
                if hit_minion:
                    continue
                for enemy in self.get_active_enemies():
                    distance_sq = (p.x - enemy.x) ** 2 + (p.y - enemy.y) ** 2
                    if distance_sq < (enemy.size + p.size) ** 2:
                        defeated = enemy.take_damage(p.damage)
                        for _ in range(2):
                            self.particles.append({
                                "x": p.x + self.fx_rng.randint(-3, 3),
                                "y": p.y + self.fx_rng.randint(-3, 3),
                                "life": 12,
                                "color": p.color,
                                "size": 2,
                            })
                        if defeated:
                            self._handle_enemy_defeat(enemy)
                        else:
                            if enemy.phase_changed:
                                self._handle_enemy_phase_change(enemy)
                            else:
                                self.play_sfx("hit")
                        if p in self.projectiles:
                            self.projectiles.remove(p)
                        break
                continue

            # Check enemy projectile collision with kernels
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
                    if getattr(p, "is_caramel_bomb", False):
                        self._detonate_caramel_bomb(p)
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
                                "x": kernel.x + self.fx_rng.randint(-5, 5),
                                "y": kernel.y + self.fx_rng.randint(-5, 5),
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
        if len(self.particles) > MAX_PARTICLES:
            self.particles = self.particles[-MAX_PARTICLES:]
        if len(self.projectiles) > MAX_PROJECTILES:
            self.projectiles = self.projectiles[-MAX_PROJECTILES:]
        self.minions = [minion for minion in self.minions if minion.alive]

        # Shockwaves
        for sw in self.shockwaves[:]:
            sw["radius"] += 3
            sw["alpha"] = max(0, sw["alpha"] - 8)
            if sw["radius"] >= sw["max_radius"] or sw["alpha"] <= 0:
                self.shockwaves.remove(sw)
        if len(self.shockwaves) > MAX_SHOCKWAVES:
            self.shockwaves = self.shockwaves[-MAX_SHOCKWAVES:]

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
            self._award_current_run(False)
            self.play_sfx("defeat")
            self.play_music("menu")
        elif not self.get_living_enemies():
            self._complete_round()
        elif self.round_timer <= 0:
            self._danger_music_active = False
            self.defeat_reason = "timeout"
            self.state = "game_over"
            self._award_current_run(False)
            self.play_sfx("defeat")
            self.play_music("menu")

    def _handle_kernel_pop(self, kernel, enemy_name=None):
        kernel.alive = False
        self.total_pops += 1
        self.play_sfx("pop")
        self.screen_shake = 15
        self.shake_intensity = 8
        self.kill_feed.append({
            "name": kernel.name,
            "enemy": enemy_name or "?",
            "timer": 180
        })
        for _ in range(16):
            angle = self.fx_rng.uniform(0, math.pi * 2)
            spd = self.fx_rng.uniform(1.5, 5.0)
            self.particles.append({
                "x": kernel.x + self.fx_rng.randint(-5, 5),
                "y": kernel.y + self.fx_rng.randint(-5, 5),
                "dx": math.cos(angle) * spd,
                "dy": math.sin(angle) * spd,
                "life": 35 + self.fx_rng.randint(0, 15),
                "color": (255, 255, self.fx_rng.randint(150, 255)),
                "size": self.fx_rng.randint(2, 5)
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
        elif self.state == "how_to_play":
            self.draw_how_to_play()
        elif self.state == "settings":
            self.draw_settings()
        elif self.state == "round_intro":
            self.draw_round_intro()
        elif self.state == "playing":
            self.draw_game()
        elif self.state == "paused":
            self.draw_game()
            self.draw_pause()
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
            angle = self.fx_rng.uniform(0, math.pi * 2)
            spd = self.fx_rng.uniform(1.5, 4.0)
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
                2.5, (255, 230, 100), 4, "BUTTER",
                fx_rng=self.fx_rng)
            splash.life = 90  # Short range
            self.projectiles.append(splash)
        self.screen_shake = 8
        self.shake_intensity = 6

    def _detonate_caramel_bomb(self, proj):
        zone_enemies = (
            self.enemies
            if self.enemies
            else ([self.enemy] if self.enemy else [])
        )
        for enemy in zone_enemies:
            if enemy.name == "CARAMEL" and enemy.alive:
                enemy.caramel_pools.append({
                    "x": proj.x,
                    "y": proj.y,
                    "radius": 52,
                    "life": 300,
                })
                break
        self.shockwaves.append({
            "x": proj.x,
            "y": proj.y,
            "radius": 5,
            "max_radius": 72,
            "color": (225, 135, 55),
            "alpha": 180,
        })
        for _ in range(12):
            angle = self.fx_rng.uniform(0, math.tau)
            speed = self.fx_rng.uniform(1.0, 3.5)
            self.particles.append({
                "x": proj.x,
                "y": proj.y,
                "dx": math.cos(angle) * speed,
                "dy": math.sin(angle) * speed,
                "life": 30,
                "color": (225, 135, 55),
                "size": 4,
            })
        self.screen_shake = 6
        self.shake_intensity = 4

    def draw_game(self):
        background = (
            (5, 5, 8)
            if self.profile["settings"]["high_contrast"]
            else COL_BG
        )
        self.screen.fill(background)

        # Screen shake
        sx, sy = 0, 0
        if self.screen_shake > 0 and not self.profile["settings"]["reduced_shake"]:
            sx = self.fx_rng.randint(-self.shake_intensity, self.shake_intensity)
            sy = self.fx_rng.randint(-self.shake_intensity, self.shake_intensity)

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
                    font = get_font(14)
                    slip_text = font.render("SLIPPERY!", True, (255, 230, 100))
                    self.screen.blit(slip_text, (int(bt["x"]) + sx - slip_text.get_width()//2,
                                                int(bt["y"]) + sy - 6))

            for pool in zone_enemy.caramel_pools:
                radius = int(pool["radius"])
                pool_surface = pygame.Surface(
                    (radius * 2 + 4, radius * 2 + 4),
                    pygame.SRCALPHA,
                )
                alpha = min(105, 30 + pool["life"] // 5)
                pygame.draw.circle(
                    pool_surface,
                    (120, 60, 20, alpha),
                    (radius + 2, radius + 2),
                    radius,
                )
                pygame.draw.circle(
                    pool_surface,
                    (240, 155, 65, min(150, alpha + 30)),
                    (radius + 2, radius + 2),
                    radius,
                    3,
                )
                self.screen.blit(
                    pool_surface,
                    (
                        int(pool["x"]) + sx - radius - 2,
                        int(pool["y"]) + sy - radius - 2,
                    ),
                )
                sticky = get_font(14).render(
                    "STICKY", True, (255, 220, 150))
                self.screen.blit(
                    sticky,
                    (
                        int(pool["x"]) + sx - sticky.get_width() // 2,
                        int(pool["y"]) + sy - 7,
                    ),
                )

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
                        fx = int(ft["x"]) + sx + self.fx_rng.randint(-r//2, r//2)
                        fy = int(ft["y"]) + sy + self.fx_rng.randint(-r//2, r//2)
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
                font = get_font(24)
                warn = font.render("CHARGING INFERNO!", True, (255, 80, 30))
                self.screen.blit(warn, (int(zone_enemy.x) + sx - warn.get_width()//2,
                                       int(zone_enemy.y) + sy - 50))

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
            kernel.draw(
                self.screen, self.frame, self.flashes_reduced())

        # Draw enemies (all of them for multi-boss modes)
        draw_enemies = self.get_active_enemies()
        for enemy in draw_enemies:
            enemy.draw(
                self.screen, self.frame, self.flashes_reduced())
        for minion in self.minions:
            minion.draw(self.screen, self.flashes_reduced())

        # HUD
        self.draw_hud()

        # Kill feed (top-right corner)
        feed_y = 65
        feed_font = get_font(18)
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
            scale = (
                1.0
                if self.flashes_reduced()
                else 1.0 + (self.countdown % 60) / 60.0 * 0.5
            )
            cf = get_font(int(120 * scale))
            rendered = cf.render(ct, True, cc)
            self.screen.blit(rendered, (WIDTH//2 - rendered.get_width()//2, HEIGHT//2 - rendered.get_height()//2))

            enemy_name = self.get_current_enemy_type()["name"]
            encounter = (
                "Caramel's Showdown"
                if self.game_mode == "caramel_showdown"
                else f"Round {self.round_num + 1}"
            )
            info = self.font_small.render(
                f"{encounter}: Watch out for {enemy_name}!",
                True,
                (255, 200, 100),
            )
            self.screen.blit(info, (WIDTH//2 - info.get_width()//2, HEIGHT//2 + 80))

        # "GO!" flash right after countdown ends
        elif hasattr(self, '_go_flash') and self._go_flash > 0:
            self._go_flash -= 1
            go_scale = (
                1.0
                if self.flashes_reduced()
                else 1.5 + self._go_flash / 30.0 * 0.5
            )
            go_font = get_font(int(80 * go_scale))
            go_text = go_font.render("GO!", True, (50, 255, 100))
            go_alpha = int(self._go_flash * 8)
            self.screen.blit(go_text, (WIDTH//2 - go_text.get_width()//2, HEIGHT//2 - go_text.get_height()//2))

        # Boss ability announcement
        if self._ability_announce and self._ability_announce["timer"] > 0:
            self._ability_announce["timer"] -= 1
            t = self._ability_announce["timer"]
            if self.flashes_reduced():
                scale = 1.0
            elif t > 60:
                # Slide in
                scale = 1.2
            else:
                scale = 1.0 + t / 60.0 * 0.3
            ab_font = get_font(int(36 * scale))
            ab_text = ab_font.render(self._ability_announce["text"], True, self._ability_announce["color"])
            ab_y = HEIGHT//2 - 100 + (90 - t) * 0.3
            # Dark backing
            backing = pygame.Surface((ab_text.get_width() + 20, ab_text.get_height() + 10), pygame.SRCALPHA)
            backing.fill((0, 0, 0, min(150, t * 3)))
            self.screen.blit(backing, (WIDTH//2 - backing.get_width()//2, int(ab_y) - 5))
            self.screen.blit(ab_text, (WIDTH//2 - ab_text.get_width()//2, int(ab_y)))

    def draw_hud(self):
        # Top bar
        hud_bg = pygame.Surface((WIDTH, 58), pygame.SRCALPHA)
        hud_bg.fill((0, 0, 0, 150))
        self.screen.blit(hud_bg, (0, 0))
        hud_rects = {}

        # Round info (mode-aware)
        if self.game_mode == "endless":
            round_text = self.font_small.render(
                f"ENDLESS Wave {self.endless_round + 1}",
                True,
                (100, 255, 100),
            )
        elif self.game_mode == "blitz":
            round_text = self.font_small.render(
                "BLITZ!", True, (255, 80, 80))
        elif self.game_mode == "caramel_showdown":
            round_text = self.font_small.render(
                "CARAMEL'S SHOWDOWN",
                True,
                (225, 135, 55),
            )
        elif self.game_mode == "boss_rush":
            round_text = self.font_small.render(
                f"BOSS RUSH {self.round_num + 1}/{BOSS_COUNT}",
                True,
                (255, 150, 50),
            )
        elif self.game_mode == "duos":
            round_text = self.font_small.render(
                f"DUOS {self.round_num + 1}/{BOSS_COUNT}",
                True,
                (150, 150, 255),
            )
        else:
            round_text = self.font_small.render(
                f"ROUND {self.round_num + 1}/{BOSS_COUNT}",
                True,
                (255, 200, 100),
            )
        round_rect = round_text.get_rect(topleft=(10, 4))
        self.screen.blit(round_text, round_rect)
        hud_rects["mode"] = round_rect

        # Enemy name and aggregate boss health
        living_enemies = self.get_living_enemies()
        if living_enemies:
            active_enemy = living_enemies[0]
            enemy_text = self.font_tiny.render(
                f"vs {active_enemy.name}", True, active_enemy.type["color"])
            enemy_rect = enemy_text.get_rect(topleft=(10, 33))
            self.screen.blit(enemy_text, enemy_rect)
            hud_rects["enemy"] = enemy_rect
            boss_hp = sum(enemy.hp for enemy in living_enemies)
            boss_max_hp = sum(enemy.max_hp for enemy in living_enemies)
            boss_ratio = boss_hp / boss_max_hp if boss_max_hp else 0
            bar_x = max(130, enemy_rect.right + 12)
            bar_y, bar_w, bar_h = 35, 220, 13
            health_rect = pygame.Rect(bar_x, bar_y, bar_w, bar_h)
            pygame.draw.rect(self.screen, (45, 35, 30),
                             health_rect, 0, 4)
            pygame.draw.rect(
                self.screen, (255, 110, 60),
                (bar_x, bar_y, int(bar_w * boss_ratio), bar_h), 0, 4)
            hud_rects["health"] = health_rect
            boss_text = self.font_tiny.render(
                f"BOSS {boss_hp}/{boss_max_hp}", True, (255, 245, 220))
            self.screen.blit(
                boss_text,
                (
                    bar_x + bar_w // 2 - boss_text.get_width() // 2,
                    bar_y - 2,
                ),
            )
            phase_text = self.font_tiny.render(
                f"PHASE {max(enemy.phase for enemy in living_enemies)}",
                True,
                (255, 210, 120),
            )
            phase_rect = phase_text.get_rect(
                topleft=(bar_x + bar_w + 10, 32))
            self.screen.blit(phase_text, phase_rect)
            hud_rects["phase"] = phase_rect

        # Timer
        secs = max(0, self.round_timer // 60)
        mins = secs // 60
        secs_rem = secs % 60
        timer_color = (255, 255, 255) if secs > 30 else (255, 80, 80)
        timer_text = self.font_med.render(f"{mins}:{secs_rem:02d}", True, timer_color)
        timer_rect = timer_text.get_rect(midtop=(WIDTH // 2, 2))
        self.screen.blit(timer_text, timer_rect)
        hud_rects["timer"] = timer_rect

        # Alive count
        alive = sum(1 for k in self.kernels if k.alive)
        total = len(self.kernels)
        alive_text = self.font_tiny.render(
            f"Alive: {alive}/{total}", True, (200, 200, 200))
        alive_rect = alive_text.get_rect(topright=(WIDTH - 10, 5))
        self.screen.blit(alive_text, alive_rect)
        hud_rects["alive"] = alive_rect

        # Player HP
        player = self.get_player()
        hp_rect = None
        if player and player.alive:
            hp_text = self.font_tiny.render(
                f"HP: {player.hp}/{player.max_hp}",
                True,
                (80, 220, 80) if player.hp > 1 else (255, 80, 80),
            )
            hp_rect = hp_text.get_rect(topright=(WIDTH - 10, 32))
            self.screen.blit(hp_text, hp_rect)
            hud_rects["hp"] = hp_rect
        active_minions = sum(minion.alive for minion in self.minions)
        if active_minions:
            minion_text = self.font_tiny.render(
                f"MINIONS {active_minions}/{MAX_BOSS_MINIONS}",
                True,
                (255, 205, 120),
            )
            minion_right = hp_rect.left - 18 if hp_rect else WIDTH - 10
            minion_rect = minion_text.get_rect(
                topright=(minion_right, 32))
            self.screen.blit(minion_text, minion_rect)
            hud_rects["minions"] = minion_rect
        self._last_hud_rects = hud_rects

        # Ability indicator (bottom)
        if player and player.alive:
            ab_y = HEIGHT - 50
            kt = KERNEL_TYPES[self.player_type]
            ab_bg = pygame.Surface((250, 45), pygame.SRCALPHA)
            ab_bg.fill((0, 0, 0, 150))
            self.screen.blit(ab_bg, (WIDTH//2 - 125, ab_y))

            if player.ability_cooldown > 0:
                cd_pct = player.ability_cooldown / kt["cooldown"]
                cd_seconds = math.ceil(player.ability_cooldown / FPS)
                cd_text = self.font_small.render(
                    f"[SPACE] {kt['name']} ({cd_seconds}s)",
                    True, (120, 120, 120))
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
        options = ["START GAME", "HOW TO PLAY", "SETTINGS", "QUIT"]
        for i, opt in enumerate(options):
            color = (255, 255, 100) if i == self.menu_sel else (200, 200, 200)
            prefix = ">> " if i == self.menu_sel else "   "
            text = self.font_med.render(prefix + opt, True, color)
            self.screen.blit(text, (WIDTH//2 - text.get_width()//2, 300 + i * 55))

        hint = self.font_tiny.render("Arrow Keys + ENTER", True, (100, 100, 100))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 30))

    def draw_how_to_play(self):
        self.screen.fill((20, 15, 10))
        title = self.font_large.render("HOW TO PLAY", True, (255, 230, 100))
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 45))

        instructions = [
            ("MOVE", "Arrow keys or WASD"),
            ("ATTACK", "Automatic - combat starts after a 1 second count-in"),
            ("ABILITY", "SPACE activates Shield, Heal, or Dash"),
            ("OBJECTIVE", "Defeat every boss before time runs out"),
            ("BOSS PHASES", "Break phases at 66%/33% to charge your ability"),
            ("PAUSE", "ESC pauses the current run"),
        ]
        for index, (heading, detail) in enumerate(instructions):
            y = 155 + index * 78
            heading_surface = self.font_med.render(
                heading, True, (255, 160, 80))
            detail_surface = self.font_small.render(
                detail, True, (220, 220, 220))
            self.screen.blit(heading_surface, (180, y))
            self.screen.blit(detail_surface, (430, y + 7))

        hint = self.font_small.render(
            "Press ENTER, SPACE, or ESC to return", True, (255, 255, 100))
        self.screen.blit(
            hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 60))

    def draw_settings(self):
        self.screen.fill((20, 15, 10))
        title = self.font_large.render("SETTINGS", True, (255, 230, 100))
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 45))
        settings = self.profile["settings"]
        rows = [
            ("Music Volume", f"{int(settings['music_volume'] * 100)}%"),
            ("SFX Volume", f"{int(settings['sfx_volume'] * 100)}%"),
            ("Reduced Flash", "ON" if settings["reduced_flash"] else "OFF"),
            ("Reduced Shake", "ON" if settings["reduced_shake"] else "OFF"),
            ("High Contrast", "ON" if settings["high_contrast"] else "OFF"),
            ("Back", ""),
        ]
        for index, (label, value) in enumerate(rows):
            y = 170 + index * 75
            selected = index == self.settings_sel
            color = (255, 255, 100) if selected else (210, 210, 210)
            prefix = ">> " if selected else "   "
            text = self.font_med.render(f"{prefix}{label}", True, color)
            self.screen.blit(text, (250, y))
            if value:
                value_surface = self.font_med.render(value, True, color)
                self.screen.blit(value_surface, (760, y))
        hint = self.font_tiny.render(
            "UP/DOWN select  LEFT/RIGHT change  ESC back",
            True, (150, 150, 150))
        self.screen.blit(
            hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 40))

    def draw_pause(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        self.screen.blit(overlay, (0, 0))
        title = self.font_large.render("PAUSED", True, (255, 230, 100))
        self.screen.blit(
            title, (WIDTH//2 - title.get_width()//2, HEIGHT//2 - 100))
        resume = self.font_small.render(
            "ESC / ENTER / P - Resume", True, (230, 230, 230))
        quit_run = self.font_small.render(
            "Q / BACKSPACE - Return to menu", True, (230, 230, 230))
        self.screen.blit(
            resume, (WIDTH//2 - resume.get_width()//2, HEIGHT//2))
        self.screen.blit(
            quit_run, (WIDTH//2 - quit_run.get_width()//2, HEIGHT//2 + 45))

    def draw_mode_select(self):
        self.screen.fill((20, 15, 10))
        title = self.font_large.render("CHOOSE MODE!", True, (255, 230, 100))
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 15))

        for i, mode in enumerate(GAME_MODE_OPTIONS):
            y_pos = 100 + i * 105
            is_selected = (i == self.mode_sel)

            # Selection box
            if is_selected:
                box_surf = pygame.Surface((700, 88), pygame.SRCALPHA)
                box_surf.fill((*mode["color"][:3], 25))
                pygame.draw.rect(box_surf, mode["color"], (0, 0, 700, 88), 3, 8)
                self.screen.blit(box_surf, (WIDTH//2 - 350, y_pos - 6))
                prefix = ">> "
            else:
                prefix = "   "

            # Mode name
            name_color = mode["color"] if is_selected else (150, 150, 150)
            name_text = self.font_small.render(prefix + mode["name"], True, name_color)
            self.screen.blit(name_text, (WIDTH//2 - 320, y_pos))

            # Description
            desc_color = (220, 220, 220) if is_selected else (120, 120, 120)
            desc_text = self.font_tiny.render(mode["desc"], True, desc_color)
            self.screen.blit(desc_text, (WIDTH//2 - 320, y_pos + 29))

            # Detail
            detail_color = mode["color"] if is_selected else (100, 100, 100)
            detail_text = self.font_tiny.render(mode["detail"], True, detail_color)
            self.screen.blit(detail_text, (WIDTH//2 - 320, y_pos + 55))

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
            sub = self.font_med.render(f"ALL {BOSS_COUNT} BOSSES - STAGGERED!", True, (255, 150, 50))
            self.screen.blit(sub, (WIDTH//2 - sub.get_width()//2, 160))
            # Show all enemy icons
            for i, et in enumerate(ROUND_ENEMIES):
                x = WIDTH//2 - ((BOSS_COUNT - 1) * 80)//2 + i * 80
                pygame.draw.circle(self.screen, et["color"], (x, 300), 35)
                name = self.font_tiny.render(et["name"], True, et["color"])
                self.screen.blit(name, (x - name.get_width()//2, 345))
            stats = self.font_tiny.render(f"20 AI kernels • 75 seconds • DEFEAT ALL {BOSS_COUNT}", True, (200, 200, 200))
            self.screen.blit(stats, (WIDTH//2 - stats.get_width()//2, 420))
        elif self.game_mode == "endless":
            round_text = self.font_large.render(f"ENDLESS - WAVE {self.endless_round + 1}", True, (100, 255, 100))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 80))
            enemy = ROUND_ENEMIES[self.endless_round % BOSS_COUNT]
            enemy_name = self.font_med.render(f"vs {enemy['name']}", True, enemy["color"])
            self.screen.blit(enemy_name, (WIDTH//2 - enemy_name.get_width()//2, 180))
            pygame.draw.circle(self.screen, enemy["color"], (WIDTH//2, 300), 50)
            diff = self.font_small.render(f"Difficulty: {'★' * min(5, self.endless_round + 1)}", True, (255, 200, 50))
            self.screen.blit(diff, (WIDTH//2 - diff.get_width()//2, 380))
            info = self.font_tiny.render(f"{min(20, 10 + self.endless_round * 2)} AI • 90 sec • Boss speed +{int(self.endless_round * 30)}%", True, (150, 150, 150))
            self.screen.blit(info, (WIDTH//2 - info.get_width()//2, 420))
        elif self.game_mode == "caramel_showdown":
            enemy = ROUND_ENEMIES[-1]
            round_text = self.font_large.render(
                "CARAMEL'S SHOWDOWN!",
                True,
                enemy["color"],
            )
            self.screen.blit(
                round_text,
                (WIDTH//2 - round_text.get_width()//2, 80),
            )
            enemy_name = self.font_med.render(
                "The sticky final battle",
                True,
                (255, 205, 135),
            )
            self.screen.blit(
                enemy_name,
                (WIDTH//2 - enemy_name.get_width()//2, 180),
            )
            pygame.draw.circle(
                self.screen,
                enemy["color"],
                (WIDTH//2, 300),
                50,
            )
            info = self.font_tiny.render(
                "8 AI allies • 5 HP • 90 sec • Defeat Caramel!",
                True,
                (225, 170, 110),
            )
            self.screen.blit(
                info,
                (WIDTH//2 - info.get_width()//2, 400),
            )
        elif self.game_mode == "boss_rush":
            round_text = self.font_large.render(f"BOSS RUSH {self.round_num + 1}/{BOSS_COUNT}", True, (255, 150, 50))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 80))
            enemy = ROUND_ENEMIES[self.round_num % BOSS_COUNT]
            enemy_name = self.font_med.render(f"1v1 vs {enemy['name']}", True, enemy["color"])
            self.screen.blit(enemy_name, (WIDTH//2 - enemy_name.get_width()//2, 180))
            pygame.draw.circle(self.screen, enemy["color"], (WIDTH//2, 300), 50)
            info = self.font_tiny.render("SOLO • 5 HP • Defeat the boss in 75 seconds!", True, (255, 100, 100))
            self.screen.blit(info, (WIDTH//2 - info.get_width()//2, 400))
        elif self.game_mode == "duos":
            round_text = self.font_large.render(f"DUOS - ROUND {self.round_num + 1}", True, (150, 150, 255))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 80))
            idx1 = self.round_num % BOSS_COUNT
            idx2 = (self.round_num + 1) % BOSS_COUNT
            e1, e2 = ROUND_ENEMIES[idx1], ROUND_ENEMIES[idx2]
            vs_text = self.font_med.render(f"vs {e1['name']} & {e2['name']}", True, (200, 200, 255))
            self.screen.blit(vs_text, (WIDTH//2 - vs_text.get_width()//2, 180))
            pygame.draw.circle(self.screen, e1["color"], (WIDTH//2 - 80, 300), 40)
            pygame.draw.circle(self.screen, e2["color"], (WIDTH//2 + 80, 300), 40)
            info = self.font_tiny.render("10 AI • 2 bosses • 90 sec", True, (150, 150, 150))
            self.screen.blit(info, (WIDTH//2 - info.get_width()//2, 400))
        else:
            # Classic
            enemy = ROUND_ENEMIES[self.round_num % BOSS_COUNT]
            round_text = self.font_large.render(f"ROUND {self.round_num + 1}", True, (255, 200, 100))
            self.screen.blit(round_text, (WIDTH//2 - round_text.get_width()//2, 100))
            enemy_name = self.font_med.render(f"vs {enemy['name']}", True, enemy["color"])
            self.screen.blit(enemy_name, (WIDTH//2 - enemy_name.get_width()//2, 200))
            desc = self.font_small.render(enemy["desc"], True, (200, 200, 200))
            self.screen.blit(desc, (WIDTH//2 - desc.get_width()//2, 260))
            pygame.draw.circle(self.screen, enemy["color"], (WIDTH//2, 370), 50)
            stats = self.font_tiny.render(f"20 AI kernels • 90 sec • Defeat {enemy['name']}!", True, (150, 150, 150))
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
        max_hp = (
            5
            if self.game_mode in ("boss_rush", "caramel_showdown")
            else 3
        )

        if self.game_mode == "endless":
            stats = [
                f"Wave {self.endless_round + 1} boss defeated!",
                f"Kernels popped: {popped}/{total_kernels}",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
                f"Waves survived: {self.endless_round + 1}",
            ]
        elif self.game_mode == "boss_rush":
            stats = [
                f"You defeated {ROUND_ENEMIES[self.round_num % BOSS_COUNT]['name']}!",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
                f"Bosses beaten: {self.rounds_won}/{BOSS_COUNT}",
            ]
        elif self.game_mode == "caramel_showdown":
            stats = [
                "Caramel has been cracked!",
                f"Kernels popped: {popped}/{total_kernels}",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
                "Showdown complete: 1/1",
            ]
        elif self.game_mode == "blitz":
            stats = [
                "You defeated the BLITZ bosses!",
                f"Kernels popped: {popped}/{total_kernels}",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
            ]
        else:
            stats = [
                f"You defeated Round {self.round_num + 1}!",
                f"Kernels popped: {popped}/{total_kernels}",
                f"Your HP remaining: {player.hp if player else 0}/{max_hp}",
                f"Rounds won: {self.rounds_won}/{BOSS_COUNT}",
            ]
        for i, s in enumerate(stats):
            color = (200, 255, 200) if i == 0 else (200, 200, 200)
            st = self.font_med.render(s, True, color)
            self.screen.blit(st, (WIDTH//2 - st.get_width()//2, 220 + i * 50))

        # Hint
        if self.game_mode == "endless":
            hint = self.font_small.render("Press ENTER for next wave!", True, (255, 255, 100))
        elif self.game_mode in ("blitz", "caramel_showdown"):
            hint = self.font_small.render("Press ENTER for VICTORY!", True, (255, 255, 100))
        elif self.round_num + 1 >= BOSS_COUNT:
            hint = self.font_small.render("Press ENTER for FINAL RESULTS!", True, (255, 255, 100))
        else:
            next_enemy = ROUND_ENEMIES[
                (self.round_num + 1) % BOSS_COUNT]["name"]
            hint = self.font_small.render(f"Press ENTER for Round {self.round_num + 2} vs {next_enemy}!", True, (255, 255, 100))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 60))

    def draw_game_over(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        text = self.font_large.render("YOU GOT POPPED!", True, (255, 80, 80))
        self.screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT//2 - 80))

        enemy_name = self.get_current_enemy_type()["name"]
        if self.defeat_reason == "timeout":
            timeout_text = (
                "Time ran out! The bosses survived!"
                if self.game_mode in ("blitz", "duos")
                else f"Time ran out! {enemy_name} survived!"
            )
            reason = self.font_med.render(
                timeout_text, True, (255, 200, 100))
        elif self.game_mode == "endless":
            reason = self.font_med.render(f"{enemy_name} got you in Wave {self.endless_round + 1}!", True, (255, 200, 100))
        elif self.game_mode == "boss_rush":
            reason = self.font_med.render(f"{enemy_name} popped you! 1v1 is TOUGH!", True, (255, 200, 100))
        elif self.game_mode == "caramel_showdown":
            reason = self.font_med.render(
                "Caramel ended the showdown!",
                True,
                (255, 200, 100),
            )
        elif self.game_mode in ("blitz", "duos"):
            reason = self.font_med.render(
                "The bosses popped you!", True, (255, 200, 100))
        else:
            reason = self.font_med.render(f"{enemy_name} got you in Round {self.round_num + 1}!", True, (255, 200, 100))
        self.screen.blit(reason, (WIDTH//2 - reason.get_width()//2, HEIGHT//2 - 10))

        if self.game_mode == "endless":
            stats = self.font_small.render(f"Waves survived: {self.endless_round}  |  Total pops seen: {self.total_pops}", True, (200, 200, 200))
        else:
            stats = self.font_small.render(f"Rounds survived: {self.rounds_won}  |  Total pops seen: {self.total_pops}", True, (200, 200, 200))
        self.screen.blit(stats, (WIDTH//2 - stats.get_width()//2, HEIGHT//2 + 40))
        self.draw_reward_summary(HEIGHT//2 + 72)

        hint = self.font_small.render("Press ENTER to return to menu", True, (200, 200, 200))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT//2 + 165))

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

        victory_messages = {
            "classic": f"You conquered all {BOSS_COUNT} rounds!",
            "blitz": f"You defeated all {BOSS_COUNT} bosses!",
            "duos": "You conquered every boss duo!",
            "boss_rush": "You completed the Boss Rush!",
            "endless": "An endless legend!",
            "caramel_showdown": "You won Caramel's Showdown!",
        }
        sub = self.font_med.render(
            victory_messages[self.game_mode], True, (200, 255, 200))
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

        if self.game_mode == "caramel_showdown":
            boss_target = 1
        elif self.game_mode == "duos":
            boss_target = BOSS_COUNT * 2
        else:
            boss_target = BOSS_COUNT
        stats = self.font_med.render(
            f"Bosses: {len(self.bosses_defeated)}/{boss_target}"
            f"  |  Minions: {self.minions_defeated}"
            f"  |  Pops: {self.total_pops}",
            True,
            (200, 200, 200),
        )
        self.screen.blit(stats, (WIDTH//2 - stats.get_width()//2, 420))
        self.draw_reward_summary(475)

        hint = self.font_small.render("Press ENTER to return to menu", True, (200, 200, 200))
        self.screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 60))

    def draw_reward_summary(self, y):
        if not self.reward_summary:
            return
        reward = self.font_small.render(
            f"Rewards: +{self.reward_summary['xp']} XP  +{self.reward_summary['corn']} corn",
            True, (255, 230, 100))
        self.screen.blit(reward, (WIDTH//2 - reward.get_width()//2, y))
        if self.reward_summary["unlocked"]:
            unlock = self.font_small.render(
                f"Unlocked: {', '.join(self.reward_summary['unlocked'])}",
                True, (120, 255, 180))
            self.screen.blit(
                unlock, (WIDTH//2 - unlock.get_width()//2, y + 30))
        if self.reward_summary.get("milestones"):
            milestones = self.font_small.render(
                f"Milestones: {', '.join(self.reward_summary['milestones'])}",
                True,
                (255, 190, 110),
            )
            offset = 60 if self.reward_summary["unlocked"] else 30
            self.screen.blit(
                milestones,
                (WIDTH // 2 - milestones.get_width() // 2, y + offset),
            )


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    game = PopcornGame()
    game.run()
