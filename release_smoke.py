import os
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import popcorn
from popcorn_profile import ProfileStore


def run_mode(mode, seed):
    with tempfile.TemporaryDirectory() as temp_dir:
        profile_path = Path(temp_dir) / "profile.json"
        game = popcorn.PopcornGame(
            profile_path=profile_path,
            seed=seed,
        )
        game.play_music = lambda name: None
        game.play_sfx = lambda name: None
        game.game_mode = mode
        game.run_id = f"smoke-{mode}-{seed}"
        game.setup_round()
        game.countdown = 0
        for _ in range(90 * popcorn.FPS + 1):
            player = game.get_player()
            if player and player.alive:
                player.dashing = True
                player.dash_timer = 2
            game.update()
            if game.state != "playing":
                break
        if game.state != "round_end":
            raise RuntimeError(f"{mode} smoke ended in {game.state}")
        if mode == "caramel_showdown":
            completed_profile = ProfileStore(profile_path).load()
            if completed_profile["records"]["caramel_showdown_wins"] != 1:
                raise RuntimeError(
                    "Caramel's Showdown win was not saved at round completion"
                )
            game.handle_keydown(pygame.K_RETURN)
            if game.state != "victory":
                raise RuntimeError(
                    f"Caramel's Showdown ended in {game.state}, not victory"
                )
            reloaded_profile = ProfileStore(profile_path).load()
            if reloaded_profile["records"]["caramel_showdown_wins"] != 1:
                raise RuntimeError(
                    "Caramel's Showdown win was not idempotent after victory"
                )
        game.draw()


def main():
    popcorn.PopcornGame.play_music = lambda self, name: None
    for index, mode in enumerate(popcorn.GAME_MODE_KEYS):
        run_mode(mode, 100 + index)
    pygame.quit()
    print("Popcorn release smoke passed for all six modes.")


if __name__ == "__main__":
    main()
