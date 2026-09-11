import json
import os
import random
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import popcorn
from popcorn_input import Action, action_for_event
from popcorn_profile import ProfileStore
from popcorn_runtime import RuntimeContext


class FakeSound:
    def stop(self):
        pass

    def set_volume(self, volume):
        self.volume = volume

    def play(self, loops=0):
        return self


class PopcornGameTests(unittest.TestCase):
    def create_game(self, mode="classic", seed=7, profile_path=None):
        music_patch = patch.object(popcorn.PopcornGame, "play_music")
        mocked_music = music_patch.start()
        self.addCleanup(music_patch.stop)
        game = popcorn.PopcornGame(profile_path=profile_path, seed=seed)
        game.game_mode = mode
        game.setup_round()
        return game, mocked_music

    def test_boss_damage_advances_phases_and_defeats_once(self):
        boss = popcorn.RoundEnemy(popcorn.ROUND_ENEMIES[0], (50, 60, 1000, 680))

        self.assertFalse(boss.take_damage(620))
        self.assertEqual(2, boss.phase)
        self.assertGreater(boss.speed, boss.base_speed)
        self.assertLess(boss.fire_rate, boss.base_fire_rate)

        self.assertFalse(boss.take_damage(600))
        self.assertEqual(3, boss.phase)

        self.assertTrue(boss.take_damage(boss.hp))
        self.assertFalse(boss.alive)
        self.assertEqual(0, boss.hp)
        self.assertFalse(boss.take_damage(100))

    def test_caramel_is_memorable_final_boss_with_distinct_attacks(self):
        caramel_type = popcorn.ROUND_ENEMIES[-1]
        boss = popcorn.RoundEnemy(
            caramel_type, (50, 60, 1000, 680), rng=random.Random(4))
        kernels = [popcorn.Kernel(200, 200, "Target", 0)]

        self.assertEqual("CARAMEL", caramel_type["name"])
        self.assertEqual(5, popcorn.BOSS_COUNT)
        basic = boss.create_projectiles(kernels)
        ability = boss.use_ability(kernels, [], [])

        self.assertEqual(3, len(basic))
        self.assertTrue(ability)
        self.assertTrue(all(
            getattr(projectile, "is_caramel_bomb", False)
            for projectile in ability
        ))

    def test_salt_is_an_accessible_second_boss(self):
        salt_type = popcorn.ROUND_ENEMIES[1]
        boss = popcorn.RoundEnemy(
            salt_type,
            (50, 60, 1000, 680),
            rng=random.Random(4),
        )
        target = popcorn.Kernel(200, 200, "Target", 0)

        self.assertEqual("SALT", salt_type["name"])
        self.assertLessEqual(salt_type["speed"], 2.35)
        self.assertGreaterEqual(salt_type["fire_rate"], 40)
        self.assertLessEqual(salt_type["proj_speed"], 4.6)
        self.assertLessEqual(salt_type["max_hp"], 1750)
        self.assertGreaterEqual(salt_type["ability_cooldown"], 420)

        projectiles = boss.create_projectiles([target])
        boss.use_ability([target], [], [])
        ring = boss.salt_rings[0]

        self.assertEqual(3, len(projectiles))
        self.assertEqual(90, ring["radius"])
        self.assertEqual(180, ring["life"])
        self.assertEqual(0.3, ring["close_speed"])
        self.assertEqual(10, ring["edge_width"])
        self.assertEqual(0.8, ring["push"])
        self.assertEqual(18, popcorn.BOSS_MINION_TYPES["SALT"]["hp"])
        self.assertEqual(135, popcorn.BOSS_MINION_TYPES["SALT"]["attack_rate"])

        boss.update()
        self.assertAlmostEqual(89.7, ring["radius"])
        trapped = popcorn.Kernel(
            ring["x"] + ring["radius"],
            ring["y"],
            "Trapped",
            0,
        )
        before_x = trapped.x
        boss.apply_zone_effects([trapped])
        self.assertAlmostEqual(before_x - 0.8, trapped.x)

    def test_every_boss_has_a_bounded_telegraphed_minion(self):
        self.assertEqual(
            {enemy["name"] for enemy in popcorn.ROUND_ENEMIES},
            set(popcorn.BOSS_MINION_TYPES),
        )
        for enemy in popcorn.ROUND_ENEMIES:
            with self.subTest(enemy=enemy["name"]):
                minion = popcorn.BossMinion(
                    enemy["name"],
                    200,
                    200,
                    (50, 60, 1000, 680),
                    rng=random.Random(2),
                )
                kernel = popcorn.Kernel(300, 300, "Target", 0)
                for _ in range(popcorn.BossMinion.TELEGRAPH_FRAMES):
                    self.assertEqual([], minion.update([kernel]))
                self.assertEqual(0, minion.activation_delay)
                produced = []
                for _ in range(minion.attack_rate + 30):
                    produced.extend(minion.update([kernel]))
                    if produced:
                        break
                self.assertTrue(produced)

    def test_phase_spawns_are_globally_capped_and_do_not_softlock(self):
        game, _ = self.create_game()
        for index in range(popcorn.MAX_BOSS_MINIONS + 4):
            enemy = popcorn.RoundEnemy(
                popcorn.ROUND_ENEMIES[index % popcorn.BOSS_COUNT],
                game.arena,
                rng=game.game_rng,
                fx_rng=game.fx_rng,
            )
            enemy.phase_changed = 2
            game._handle_enemy_phase_change(enemy)

        self.assertEqual(popcorn.MAX_BOSS_MINIONS, len(game.minions))
        game.countdown = 0
        game.enemy.alive = False
        game.update()
        self.assertEqual("round_end", game.state)
        self.assertFalse(game.minions)

    def test_each_boss_has_a_two_minion_spawn_budget(self):
        game, _ = self.create_game()
        enemy = game.enemy

        first = game._spawn_boss_minion(enemy)
        second = game._spawn_boss_minion(enemy)
        third = game._spawn_boss_minion(enemy)

        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertIsNone(third)
        self.assertEqual(2, enemy.minions_spawned)

    def test_player_projectiles_do_not_damage_kernels(self):
        game, _ = self.create_game()
        game.countdown = 0
        game.player_fire_timer = 999
        player = game.get_player()
        initial_hp = player.hp
        game.projectiles.append(popcorn.Projectile(
            player.x, player.y, 0, 0, 0,
            (255, 255, 100), 5, "PLAYER",
            owner="player", damage=999,
        ))

        game.update()

        self.assertEqual(initial_hp, player.hp)

    def test_ai_ignores_friendly_projectiles(self):
        kernel = popcorn.Kernel(300, 300, "Friendly", 0)
        kernel.ai_target_x = kernel.x
        kernel.ai_target_y = kernel.y
        kernel.ai_dodge_timer = 30
        friendly_projectile = popcorn.Projectile(
            kernel.x + 1, kernel.y, 1, 0, 10,
            (255, 255, 100), 5, "PLAYER", owner="player",
        )

        with patch("popcorn.random.random", return_value=1.0):
            kernel.ai_update(
                (50, 60, 1000, 680),
                [friendly_projectile],
                900,
                700,
                [kernel],
            )

        self.assertEqual((300, 300), (kernel.x, kernel.y))

    def test_active_play_automatically_fires_at_boss(self):
        game, _ = self.create_game()
        game.countdown = 0
        game.player_fire_timer = 0

        game.update()

        self.assertTrue(any(
            projectile.owner == "player"
            for projectile in game.projectiles
        ))

    def test_first_action_starts_after_one_second_count_in(self):
        game, _ = self.create_game()

        for _ in range(popcorn.OPENING_COUNTDOWN_FRAMES):
            game.update()

        self.assertEqual(0, game.countdown)
        self.assertFalse(game.projectiles)
        game.update()
        self.assertTrue(any(
            projectile.owner == "player"
            for projectile in game.projectiles
        ))

    def test_phase_break_announces_escalation_and_charges_ability(self):
        game, _ = self.create_game()
        player = game.get_player()
        player.ability_cooldown = 180
        enemy = game.enemy

        enemy.take_damage(int(enemy.max_hp * 0.4))
        game._handle_enemy_phase_change(enemy)

        self.assertEqual(2, enemy.phase)
        self.assertEqual(120, player.ability_cooldown)
        self.assertIn("PHASE 2", game._ability_announce["text"])
        self.assertTrue(game.shockwaves)

    def test_defeating_all_bosses_completes_round(self):
        game, mocked_music = self.create_game()
        game.countdown = 0
        game.enemy.take_damage(game.enemy.max_hp)

        game.update()

        self.assertEqual("round_end", game.state)
        self.assertEqual(1, game.rounds_won)
        mocked_music.assert_called_with("victory")

    def test_how_to_play_and_pause_navigation(self):
        game, _ = self.create_game()
        game.state = "menu"
        game.menu_sel = 1

        game.handle_keydown(pygame.K_RETURN)
        self.assertEqual("how_to_play", game.state)
        game.handle_keydown(pygame.K_ESCAPE)
        self.assertEqual("menu", game.state)

        game.state = "playing"
        game.handle_keydown(pygame.K_ESCAPE)
        self.assertEqual("paused", game.state)
        game.handle_keydown(pygame.K_p)
        self.assertEqual("playing", game.state)
        game.handle_keydown(pygame.K_p)
        self.assertEqual("paused", game.state)
        game.handle_keydown(pygame.K_ESCAPE)
        self.assertEqual("playing", game.state)

        pause_event = pygame.event.Event(
            pygame.JOYBUTTONDOWN,
            button=7,
            joy=0,
        )
        game.handle_event(pause_event)
        self.assertEqual("paused", game.state)

    def test_controller_dpad_moves_until_neutral(self):
        game, _ = self.create_game()
        game.countdown = 0
        player = game.get_player()
        start_x = player.x

        with patch("pygame.joystick.get_count", return_value=0):
            game.handle_event(pygame.event.Event(
                pygame.JOYHATMOTION,
                value=(1, 0),
                joy=0,
                hat=0,
            ))
            game.update()
            first_x = player.x
            game.update()
            second_x = player.x

            self.assertGreater(first_x, start_x)
            self.assertGreater(second_x, first_x)

            game.handle_event(pygame.event.Event(
                pygame.JOYHATMOTION,
                value=(0, 0),
                joy=0,
                hat=0,
            ))
            game.update()
        self.assertEqual(second_x, player.x)

    def test_endless_wave_five_countdown_renders(self):
        game, _ = self.create_game("endless")
        game.round_num = 4
        game.endless_round = 4
        game.setup_round()

        game.draw()

        self.assertEqual("playing", game.state)

    def test_music_is_generated_once_per_track(self):
        fake_sound = FakeSound()
        with (
            patch.object(
                popcorn.MusicGenerator,
                "generate_menu_music",
                return_value=fake_sound,
            ) as generate_menu,
            patch.object(
                popcorn.MusicGenerator,
                "play_loop",
                return_value=fake_sound,
            ),
        ):
            game = popcorn.PopcornGame()
            game.play_music("menu")

        self.assertEqual(1, generate_menu.call_count)
        self.assertIs(fake_sound, game.music_cache["menu"])

    def test_phase_scaling_preserves_mode_difficulty(self):
        for mode, endless_round in (("boss_rush", 0), ("endless", 5)):
            with self.subTest(mode=mode):
                game, _ = self.create_game(mode)
                if mode == "endless":
                    game.endless_round = endless_round
                    game.setup_round()
                initial_speed = game.enemy.speed
                initial_fire_rate = game.enemy.fire_rate

                game.enemy.take_damage(int(game.enemy.max_hp * 0.35))

                self.assertEqual(2, game.enemy.phase)
                self.assertAlmostEqual(initial_speed * 1.15, game.enemy.speed)
                self.assertEqual(
                    max(12, int(initial_fire_rate * 0.85)),
                    game.enemy.fire_rate,
                )

    def test_endless_uses_current_wave_boss_for_display(self):
        game, _ = self.create_game("endless")
        game.endless_round = 1

        self.assertEqual("SALT", game.get_current_enemy_type()["name"])

    def test_caramel_showdown_is_the_sixth_direct_boss_mode(self):
        self.assertEqual(
            (
                "classic",
                "blitz",
                "endless",
                "duos",
                "boss_rush",
                "caramel_showdown",
            ),
            popcorn.GAME_MODE_KEYS,
        )

        game, _ = self.create_game("caramel_showdown")
        player = game.get_player()

        self.assertEqual("CARAMEL", game.enemy.name)
        self.assertEqual("CARAMEL", game.get_current_enemy_type()["name"])
        self.assertEqual(
            popcorn.CARAMEL_SHOWDOWN_AI_COUNT + 1,
            len(game.kernels),
        )
        self.assertEqual(popcorn.CARAMEL_SHOWDOWN_PLAYER_HP, player.hp)
        self.assertEqual(popcorn.CARAMEL_SHOWDOWN_PLAYER_HP, player.max_hp)
        self.assertEqual(
            popcorn.ROUND_SECONDS["caramel_showdown"] * popcorn.FPS,
            game.round_timer,
        )

        game.state = "round_intro"
        game.draw()
        game.state = "mode_select"
        game.mode_sel = len(popcorn.GAME_MODE_OPTIONS) - 1
        game.draw()
        game.handle_keydown(pygame.K_RETURN)
        self.assertEqual("caramel_showdown", game.game_mode)
        self.assertEqual("type_select", game.state)

    def test_all_modes_use_ninety_second_or_shorter_rounds(self):
        for mode in popcorn.GAME_MODE_KEYS:
            with self.subTest(mode=mode):
                game, _ = self.create_game(mode)
                self.assertLessEqual(game.round_timer, 90 * popcorn.FPS)

    def test_classic_butter_defeat_time_is_within_target(self):
        game, _ = self.create_game()
        game.countdown = 0

        for frame in range(75 * popcorn.FPS):
            player = game.get_player()
            player.dashing = True
            player.dash_timer = 2
            game.update()
            if not game.enemy.alive:
                break

        defeat_seconds = (frame + 1) / popcorn.FPS
        self.assertFalse(game.enemy.alive)
        self.assertGreaterEqual(defeat_seconds, 45)
        self.assertLessEqual(defeat_seconds, 75)

    def test_every_classic_boss_is_beatable_within_round_timer(self):
        for round_num, boss_type in enumerate(popcorn.ROUND_ENEMIES):
            with self.subTest(boss=boss_type["name"]):
                game, _ = self.create_game(seed=20 + round_num)
                game.round_num = round_num
                game.setup_round()
                game.countdown = 0

                for frame in range(90 * popcorn.FPS):
                    player = game.get_player()
                    player.dashing = True
                    player.dash_timer = 2
                    game.update()
                    if game.state != "playing":
                        break

                self.assertEqual("round_end", game.state)
                self.assertLessEqual((frame + 1) / popcorn.FPS, 90)
                self.assertIn(
                    boss_type["name"], game.bosses_defeated)

    def test_profile_rewards_are_persistent_and_idempotent(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "profile.json"
            store = ProfileStore(path)
            store.load()

            reward = store.award_run("run-1", "classic", True, 4, 12)
            duplicate = store.award_run("run-1", "classic", True, 4, 12)
            reloaded = ProfileStore(path)
            profile = reloaded.load()

        self.assertIsNotNone(reward)
        self.assertIsNone(duplicate)
        self.assertEqual(reward["xp"], profile["xp"])
        self.assertEqual(1, profile["records"]["classic_wins"])
        self.assertIn("Golden Kernel", profile["unlocked_cosmetics"])

    def test_caramel_rewards_persist_and_unlock_crown_once(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "profile.json"
            store = ProfileStore(path)
            store.load()

            reward = store.award_run(
                "caramel-run",
                "classic",
                True,
                popcorn.BOSS_COUNT,
                8,
                bosses_defeated=[
                    enemy["name"] for enemy in popcorn.ROUND_ENEMIES
                ],
                minions_defeated=6,
            )
            reloaded = ProfileStore(path)
            profile = reloaded.load()

        self.assertIn("Caramel Crown", reward["unlocked"])
        self.assertIn("Flavor Gauntlet", reward["milestones"])
        self.assertEqual(1, profile["records"]["caramel_defeats"])
        self.assertEqual(1, profile["boss_defeats"]["CARAMEL"])

    def test_repeated_boss_defeats_are_counted_as_events(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "profile.json"
            store = ProfileStore(path)
            store.load()
            bosses = [
                "BUTTER",
                "SALT",
                "FIRE",
                "MICROWAVE",
                "CARAMEL",
                "CARAMEL",
            ]

            reward = store.award_run(
                "duos-run",
                "duos",
                True,
                popcorn.BOSS_COUNT,
                4,
                bosses_defeated=bosses,
            )
            second_reward = store.award_run(
                "second-caramel-run",
                "caramel_showdown",
                True,
                1,
                1,
                bosses_defeated=["CARAMEL"],
            )
            profile = ProfileStore(path).load()

        self.assertEqual(bosses, reward["bosses"])
        self.assertEqual(7, profile["records"]["total_bosses_defeated"])
        self.assertEqual(3, profile["records"]["caramel_defeats"])
        self.assertEqual(3, profile["boss_defeats"]["CARAMEL"])
        self.assertEqual(6, profile["records"]["best_boss_streak"])
        self.assertIn("Caramel Crown", reward["unlocked"])
        self.assertIn("Flavor Gauntlet", reward["milestones"])
        self.assertNotIn("Caramel Crown", second_reward["unlocked"])

    def test_gameplay_preserves_duplicate_boss_defeat_events(self):
        game, _ = self.create_game("duos")
        first = popcorn.RoundEnemy(
            popcorn.ROUND_ENEMIES[0],
            game.arena,
            rng=game.game_rng,
            fx_rng=game.fx_rng,
        )
        second = popcorn.RoundEnemy(
            popcorn.ROUND_ENEMIES[0],
            game.arena,
            rng=game.game_rng,
            fx_rng=game.fx_rng,
        )

        game._handle_enemy_defeat(first)
        game._handle_enemy_defeat(second)

        self.assertEqual(["BUTTER", "BUTTER"], game.bosses_defeated)

    def test_caramel_showdown_wins_migrate_and_persist_once(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "profile.json"
            path.write_text(json.dumps({
                "version": 2,
                "xp": 10,
                "corn": 5,
                "records": {"classic_wins": 2},
                "boss_defeats": {},
                "rewarded_runs": [],
                "settings": {},
                "unlocked_cosmetics": ["Classic Kernel"],
            }), encoding="utf-8")
            store = ProfileStore(path)
            migrated = store.load()
            migrated_showdown_wins = migrated["records"][
                "caramel_showdown_wins"
            ]

            reward = store.award_run(
                "showdown-run",
                "caramel_showdown",
                True,
                1,
                3,
                bosses_defeated=["CARAMEL"],
                minions_defeated=1,
            )
            duplicate = store.award_run(
                "showdown-run",
                "caramel_showdown",
                True,
                1,
                3,
                bosses_defeated=["CARAMEL"],
                minions_defeated=1,
            )
            profile = ProfileStore(path).load()

        self.assertEqual(3, migrated["version"])
        self.assertEqual(0, migrated_showdown_wins)
        self.assertIsNotNone(reward)
        self.assertIsNone(duplicate)
        self.assertEqual(1, profile["records"]["caramel_showdown_wins"])
        self.assertEqual(1, profile["records"]["caramel_defeats"])

    def test_caramel_showdown_round_routes_directly_to_victory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "profile.json"
            game, _ = self.create_game(
                "caramel_showdown",
                profile_path=path,
            )
            game.run_id = "showdown-victory"
            game.countdown = 0
            enemy = game.enemy
            self.assertTrue(enemy.take_damage(enemy.hp))
            game._handle_enemy_defeat(enemy)

            game.update()

            self.assertEqual("round_end", game.state)
            self.assertEqual(
                1,
                ProfileStore(path).load()["records"][
                    "caramel_showdown_wins"
                ],
            )
            first_reward = game.reward_summary
            game.handle_keydown(pygame.K_RETURN)

            self.assertEqual("victory", game.state)
            self.assertEqual(
                1,
                ProfileStore(path).load()["records"][
                    "caramel_showdown_wins"
                ],
            )
            self.assertIs(first_reward, game.reward_summary)
            game.draw()

    def test_showdown_hud_elements_do_not_overlap(self):
        game, _ = self.create_game("caramel_showdown")

        game.draw_hud()

        names = ("mode", "enemy", "health", "phase", "timer")
        rects = game._last_hud_rects
        for index, first_name in enumerate(names):
            for second_name in names[index + 1:]:
                with self.subTest(first=first_name, second=second_name):
                    self.assertFalse(
                        rects[first_name].colliderect(rects[second_name])
                    )
        for name in names:
            self.assertTrue(
                pygame.Rect(0, 0, popcorn.WIDTH, 58).contains(rects[name])
            )

    def test_defeated_boss_hazards_are_cleared(self):
        game, _ = self.create_game("blitz")
        defeated = game.enemies[0]
        survivor = game.enemies[1]
        defeated.butter_trails.append(
            {"x": 100, "y": 100, "radius": 20, "life": 30}
        )
        defeated.salt_rings.append(
            {
                "x": 100,
                "y": 100,
                "radius": 20,
                "life": 30,
                "closing": True,
            }
        )
        defeated.fire_trail.append(
            {"x": 100, "y": 100, "radius": 20, "life": 30}
        )
        defeated.caramel_pools.append(
            {"x": 100, "y": 100, "radius": 20, "life": 30}
        )
        defeated.magnetize_active = True
        defeated.magnetize_timer = 30
        defeated.nuke_charge = 30
        defeated.inferno_pending = True
        survivor.salt_rings.append(
            {
                "x": 200,
                "y": 200,
                "radius": 20,
                "life": 30,
                "closing": True,
            }
        )

        game._handle_enemy_defeat(defeated)

        self.assertFalse(defeated.butter_trails)
        self.assertFalse(defeated.salt_rings)
        self.assertFalse(defeated.fire_trail)
        self.assertFalse(defeated.caramel_pools)
        self.assertFalse(defeated.magnetize_active)
        self.assertEqual(0, defeated.magnetize_timer)
        self.assertEqual(0, defeated.nuke_charge)
        self.assertFalse(defeated.inferno_pending)
        self.assertEqual(1, len(survivor.salt_rings))

    def test_keyboard_and_controller_map_to_actions(self):
        key_event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
        button_event = pygame.event.Event(
            pygame.JOYBUTTONDOWN, button=0, joy=0)

        self.assertEqual(Action.CONFIRM, action_for_event(key_event))
        self.assertEqual(Action.CONFIRM, action_for_event(button_event))

    def test_reduced_flash_and_result_quit_actions(self):
        game, _ = self.create_game()
        game.profile["settings"]["reduced_flash"] = True
        self.assertTrue(game.flashes_reduced())

        game.state = "game_over"
        game.handle_action(Action.QUIT_RUN)
        self.assertEqual("menu", game.state)

    def test_microwave_magnetize_creates_visible_shockwave(self):
        boss = popcorn.RoundEnemy(
            popcorn.ROUND_ENEMIES[3], (50, 60, 1000, 680))
        kernel = popcorn.Kernel(200, 200, "Target", 0)
        shockwaves = []

        boss.use_ability([kernel], [], shockwaves)

        self.assertEqual(1, len(shockwaves))
        self.assertLess(
            shockwaves[0]["radius"], shockwaves[0]["max_radius"])

    def test_fixed_step_is_equivalent_across_real_frame_rates(self):
        totals = []
        for hz in (30, 60, 120):
            runtime = RuntimeContext(seed=1)
            totals.append(sum(
                runtime.advance(1 / hz)
                for _ in range(hz * 3)
            ))
        self.assertEqual([180, 180, 180], totals)

    def test_draw_frequency_does_not_change_gameplay_rng(self):
        game_a, _ = self.create_game(seed=99)
        game_b, _ = self.create_game(seed=99)
        game_a.countdown = 0
        game_b.countdown = 0

        for _ in range(120):
            game_a.update()
            game_b.update()
            game_b.draw()

        state_a = (
            round(game_a.enemy.x, 4),
            round(game_a.enemy.y, 4),
            game_a.enemy.hp,
            [kernel.hp for kernel in game_a.kernels],
        )
        state_b = (
            round(game_b.enemy.x, 4),
            round(game_b.enemy.y, 4),
            game_b.enemy.hp,
            [kernel.hp for kernel in game_b.kernels],
        )
        self.assertEqual(state_a, state_b)

    def test_projectile_grid_returns_local_enemy_threats_only(self):
        from popcorn_runtime import ProjectileGrid

        near = popcorn.Projectile(
            100, 100, 1, 0, 1, (255, 0, 0), 2)
        far = popcorn.Projectile(
            900, 700, 1, 0, 1, (255, 0, 0), 2)
        friendly = popcorn.Projectile(
            105, 100, 1, 0, 1, (255, 255, 0), 2, owner="player")
        grid = ProjectileGrid().rebuild([near, far, friendly])

        self.assertEqual([near], grid.nearby(100, 100))

    def test_classic_and_blitz_draw_within_frame_budget(self):
        for mode in ("classic", "blitz"):
            with self.subTest(mode=mode):
                game, _ = self.create_game(mode, seed=55)
                game.play_sfx = lambda name: None
                game.countdown = 0
                for _ in range(300):
                    player = game.get_player()
                    player.dashing = True
                    player.dash_timer = 2
                    game.update()
                samples = []
                for _ in range(30):
                    started = time.perf_counter()
                    game.draw()
                    samples.append((time.perf_counter() - started) * 1000)
                self.assertLess(sum(samples) / len(samples), 16.7)


if __name__ == "__main__":
    unittest.main()
