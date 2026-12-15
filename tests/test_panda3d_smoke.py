"""Optional headless Panda3D integration smoke test."""
from __future__ import annotations

import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("panda3d"), "Panda3D is not installed")
class Panda3DSmokeTests(unittest.TestCase):
    def test_native_menu_game_and_return_flow(self):
        from engine.scene import CSMobileScene

        app = CSMobileScene(window_type="none", intro_enabled=False)
        try:
            self.assertEqual(app.scenes.active_name, "menu")
            self.assertIsNone(app.game)

            # Verify Panda3D can decode and start the repository's MP4 stream.
            # Force silent mode: this headless runner has no audio device.
            app.audio.load_sound = lambda _path: None
            self.assertTrue(app._play_intro(), "Panda3D could not load intro.mp4")
            self.assertIsNotNone(app.intro_texture)
            self.assertGreater(app.intro_duration, 0.0)
            self.assertTrue(app.intro_texture.is_playing(), "intro.mp4 did not start playing")
            self.assertGreater(app.intro_texture.get_video_width(), 0)
            self.assertGreater(app.intro_texture.get_video_height(), 0)
            app._finish_intro()
            self.assertEqual(app.scenes.active_name, "menu")

            app._start_game()
            self.assertIsNotNone(app.game)
            self.assertEqual(app.scenes.active_name, "gameplay")

            game = app.game
            drone_nodes = [entry["node"] for entry in game.targets]
            self.assertTrue(all(not node.find("**/drone-scan-ring").isEmpty() for node in drone_nodes))
            self.assertFalse(drone_nodes[2].find("**/drone-core-body").isEmpty())
            self.assertTrue(drone_nodes[0].find("**/drone-core-body").isEmpty())
            self.assertFalse(app.character.isEmpty(), "Menu character model/fallback is missing")
            target = game.targets[-1]
            target["node"].setPos(0.0, -1.0, 1.70)
            from panda3d.core import Vec3
            game.camera_controller.position = Vec3(0.0, -9.0, 1.70)
            game.camera_controller.rotate(0.0, 0.0)
            game._scan()

            self.assertEqual(game.session.scans, 1)
            self.assertEqual(game.session.tags, 1)
            self.assertGreater(game.session.score, 0)

            app._return_to_menu()
            self.assertIsNone(app.game)
            self.assertEqual(app.scenes.active_name, "menu")
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
