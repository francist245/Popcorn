class AudioManager:
    def __init__(self, generator, music_volume=0.65, sfx_volume=0.8):
        self.generator = generator
        self.music_volume = music_volume
        self.sfx_volume = sfx_volume
        self.music_cache = {}
        self.sfx_cache = {}
        self.current_music = None
        self.current_music_name = None

    def set_volumes(self, music, sfx):
        self.music_volume = max(0.0, min(1.0, music))
        self.sfx_volume = max(0.0, min(1.0, sfx))
        if self.current_music:
            self.current_music.set_volume(self.music_volume)

    def play_music(self, name):
        generators = {
            "battle": self.generator.generate_battle_music,
            "menu": self.generator.generate_menu_music,
            "victory": self.generator.generate_victory_music,
            "danger": self.generator.generate_danger_music,
        }
        if name not in generators:
            raise ValueError(f"Unknown music track: {name}")
        if self.current_music:
            self.current_music.stop()
        if name not in self.music_cache:
            self.music_cache[name] = generators[name]()
        sound = self.music_cache[name]
        sound.set_volume(self.music_volume)
        self.current_music = (
            self.generator.play_once(sound)
            if name == "victory"
            else self.generator.play_loop(sound)
        )
        self.current_music_name = name
        return self.current_music

    def play_sfx(self, name):
        specs = {
            "shot": (880, 0.035, 0.08, "pulse25"),
            "hit": (180, 0.06, 0.15, "square"),
            "ability": (660, 0.12, 0.12, "triangle"),
            "shield": (420, 0.1, 0.12, "sine"),
            "pop": (90, 0.14, 0.2, "noise"),
            "defeat": (110, 0.3, 0.16, "saw"),
            "ui": (520, 0.04, 0.08, "square"),
        }
        if name not in specs:
            raise ValueError(f"Unknown SFX: {name}")
        if name not in self.sfx_cache:
            self.sfx_cache[name] = self.generator.generate_wave(*specs[name])
        sound = self.sfx_cache[name]
        sound.set_volume(self.sfx_volume)
        sound.play()
        return sound
