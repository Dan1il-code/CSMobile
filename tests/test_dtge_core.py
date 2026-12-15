"""Dependency-light regression tests for DTGE core systems."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def load_source_module(module_name: str, relative_path: str):
    source = ROOT / relative_path
    spec = importlib.util.spec_from_file_location(module_name, source)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {source}")
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


clock_mod = load_source_module("dtge_test_clock", "engine/dtge/clock.py")
optimizer_mod = load_source_module("dtge_test_optimizer", "engine/dtge/optimization.py")
world_mod = load_source_module("dtge_test_world", "engine/dtge/world.py")
profile_mod = load_source_module("dtge_test_profile", "engine/dtge/profile.py")
session_mod = load_source_module("csmobile_test_session", "engine/session.py")


class ClockTests(unittest.TestCase):
    def test_frame_delta_is_clamped(self):
        clock = clock_mod.DTGEClock(max_delta=0.1)
        snapshot = clock.tick(0.75)
        self.assertAlmostEqual(snapshot.delta_time, 0.1)
        self.assertAlmostEqual(snapshot.elapsed_time, 0.1)

    def test_fixed_step_clock_runs_expected_steps(self):
        clock = clock_mod.FixedStepClock(step=1.0 / 60.0, max_steps=5)
        steps = []
        count = clock.advance(0.05, steps.append)
        self.assertEqual(count, 3)
        self.assertEqual(len(steps), 3)


class OptimizerTests(unittest.TestCase):
    def test_rolling_average_and_fps(self):
        optimizer = optimizer_mod.DTGEOptimizer(target_fps=60, sample_window=10, adaptive=False)
        for _ in range(10):
            snapshot = optimizer.update(0.02)
        self.assertAlmostEqual(snapshot.average_frame_time_ms, 20.0, places=5)
        self.assertAlmostEqual(snapshot.fps, 50.0, places=2)

    def test_adaptive_quality_decreases_after_sustained_slow_frames(self):
        optimizer = optimizer_mod.DTGEOptimizer(
            target_fps=60, sample_window=10, adaptive=True, change_cooldown=0
        )
        events = []
        optimizer.add_quality_listener(events.append)
        for _ in range(25):
            optimizer.update(0.05)
        self.assertEqual(optimizer.quality_level, 1)
        self.assertIn(1, events)

    def test_quality_listener_error_does_not_break_optimizer(self):
        optimizer = optimizer_mod.DTGEOptimizer()
        optimizer.add_quality_listener(lambda _level: (_ for _ in ()).throw(RuntimeError("listener")))
        optimizer.set_quality_level(1)
        snapshot = optimizer.update(1.0 / 60.0)
        self.assertEqual(snapshot.quality_level, 1)


class CollisionTests(unittest.TestCase):
    def test_arena_bounds_and_obstacles(self):
        world = world_mod.CollisionWorld(half_extent=10, player_radius=0.5)
        world.add_box(2, 2, 1, 1)
        self.assertTrue(world.is_blocked(SimpleNamespace(x=2.0, y=2.0)))
        self.assertFalse(world.is_blocked(SimpleNamespace(x=0.0, y=0.0)))
        self.assertTrue(world.is_blocked(SimpleNamespace(x=9.8, y=0.0)))


class SessionTests(unittest.TestCase):
    @staticmethod
    def advance(session, seconds):
        remaining = seconds
        while remaining > 0:
            dt = min(0.25, remaining)
            session.update(dt)
            remaining -= dt

    def test_three_round_progression_and_completion(self):
        session = session_mod.TrainingSession()
        session.start()
        self.assertEqual(session.state, "active")
        for round_index, spec in enumerate(session.rounds):
            for _ in range(spec.target_goal):
                session.record_scan()
                session.record_tag()
            if round_index < len(session.rounds) - 1:
                self.assertEqual(session.state, "intermission")
                self.advance(session, 2.5)
                self.assertEqual(session.state, "active")
                self.assertEqual(session.round_number, round_index + 2)
        self.assertEqual(session.state, "won")
        self.assertEqual(session.tags, sum(r.target_goal for r in session.rounds))
        self.assertGreater(session.score, 0)
        self.assertEqual(session.accuracy, 100.0)

    def test_timer_expiry_fails_round(self):
        session = session_mod.TrainingSession(rounds=[session_mod.RoundSpec(0.5, 2)])
        session.start()
        self.advance(session, 0.75)
        self.assertEqual(session.state, "failed")

    def test_scans_and_tags_produce_accuracy(self):
        session = session_mod.TrainingSession(rounds=[session_mod.RoundSpec(5, 5)])
        session.start()
        session.record_scan()
        session.record_scan()
        session.record_tag()
        self.assertEqual(session.accuracy, 50.0)


class ProfileTests(unittest.TestCase):
    def test_profile_saves_and_records_best_score(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            store = profile_mod.DTGEProfileStore(Path(temp_dir) / "profile.json")
            data = store.load()
            data["settings"]["quality_level"] = 0
            self.assertTrue(store.save(data))
            loaded = store.load()
            self.assertEqual(loaded["settings"]["quality_level"], 0)

            loaded = store.record_session(loaded, 1200, completed=True)
            loaded = store.record_session(loaded, 900, completed=False)
            self.assertEqual(loaded["best_score"], 1200)
            self.assertEqual(loaded["total_score"], 2100)
            self.assertEqual(loaded["completed_sessions"], 1)
            self.assertEqual(loaded["failed_sessions"], 1)


if __name__ == "__main__":
    unittest.main()
