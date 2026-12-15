"""CSMobile native Panda3D menu and gameplay entry point."""
from __future__ import annotations

import math

from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from direct.gui.OnscreenImage import OnscreenImage
from panda3d.core import AmbientLight, CardMaker, DirectionalLight, PointLight, TextNode, TransparencyAttrib, Vec4, WindowProperties

from engine.dtge import DTGEApplication, DTGEConfig
from engine.gameplay import CSMobileGame


class CSMobileScene(DTGEApplication):
    """Android-ready native application with a menu and playable arena."""

    def __init__(self, window_type=None, intro_enabled=True):
        super().__init__(DTGEConfig(
            title="CSMobile",
            background=(0.035, 0.052, 0.057, 1),
            window_type=window_type,
        ))
        if self.win is not None:
            props = WindowProperties()
            props.setTitle("CSMobile")
            self.win.requestProperties(props)
        self.elapsed = 0.0
        self.notice = None
        self.game = None
        self.menu_root = self.scenes.create("menu")
        self.menu_ui = []
        self.settings_ui = []
        self.profile_ui = []
        self.intro_texture = None
        self.intro_card = None
        self.intro_sound = None
        self.intro_skip_button = None
        self.intro_started_at = 0.0
        self._show_boot_splash()
        self._setup_lighting()
        self._build_environment()
        self.character = self._build_character()
        self._build_interface()
        self._build_logo()
        self._build_settings_panel()
        self._build_profile_panel()
        self.taskMgr.add(self._animate_scene, "csmobile-menu-animation")
        self.menu_root.hide()
        for item in self.menu_ui:
            item.hide()
        if intro_enabled:
            self.taskMgr.doMethodLater(1.0, self._begin_intro, "dtge-start-intro")
        else:
            self._show_main_menu()

    def _show_boot_splash(self):
        self.boot_splash = OnscreenText(text="CSMOBILE\n\nDTGE / DAN1IL TEAM GAME ENGINE\nINITIALIZING", pos=(0, 0.05), scale=0.055, fg=(0.91, 0.72, 0.36, 1), align=TextNode.ACenter, mayChange=False)

    def _hide_boot_splash(self, task):
        if self.boot_splash:
            self.boot_splash.destroy()
            self.boot_splash = None
        return task.done

    def _begin_intro(self, task):
        """Play intro.mp4 when present; otherwise continue to the main menu."""
        if self.boot_splash:
            self.boot_splash.destroy()
            self.boot_splash = None
        if not self._play_intro():
            self._show_main_menu()
        return task.done

    def _play_intro(self):
        intro_path = self.assets.path("intro.mp4")
        if not intro_path.is_file():
            return False

        try:
            movie = self.loader.loadTexture(self.assets.panda_path("intro.mp4"))
            if movie is None or not hasattr(movie, "play"):
                return False

            set_loop_count = getattr(movie, "set_loop_count", None) or getattr(movie, "setLoopCount", None)
            if set_loop_count is not None:
                set_loop_count(1)

            maker = CardMaker("csmobile-intro-video")
            aspect = max(0.75, float(self.getAspectRatio()))
            video_width = 0
            video_height = 0
            get_width = getattr(movie, "get_video_width", None) or getattr(movie, "getVideoWidth", None)
            get_height = getattr(movie, "get_video_height", None) or getattr(movie, "getVideoHeight", None)
            try:
                video_width = int(get_width()) if get_width else 0
                video_height = int(get_height()) if get_height else 0
            except Exception:
                video_width = video_height = 0
            video_aspect = (video_width / video_height) if video_width > 0 and video_height > 0 else aspect
            if video_aspect > aspect:
                half_height = aspect / video_aspect
                maker.setFrame(-aspect, aspect, -half_height, half_height)
            else:
                maker.setFrame(-video_aspect, video_aspect, -1.0, 1.0)
            card = self.aspect2d.attachNewNode(maker.generate())
            card.setTexture(movie)
            card.setDepthTest(False)
            card.setDepthWrite(False)
            card.setBin("fixed", 100)

            self.intro_texture = movie
            self.intro_card = card

            # Start the MovieTexture explicitly. Audio decoding is optional:
            # an unsupported MP4 audio stream must never prevent the picture
            # from appearing.
            sound = self.audio.load_sound("intro.mp4")
            self.intro_sound = sound
            self.intro_audio_synced = False
            if sound is not None:
                try:
                    synchronize = getattr(movie, "synchronize_to", None) or getattr(movie, "synchronizeTo", None)
                    if synchronize is not None:
                        synchronize(sound)
                        self.intro_audio_synced = self.audio.play(sound, volume=1.0, loop=False)
                except Exception as audio_exc:
                    print("CSMobile intro audio unavailable; continuing silently:", audio_exc)
                    self.intro_audio_synced = False
                if not self.intro_audio_synced:
                    self.audio.unload(sound)
                    self.intro_sound = None

            # When audio synchronization succeeds, Panda3D advances the
            # movie from the audio clock. Otherwise start the video silently.
            if not self.intro_audio_synced:
                movie.play()

            get_length = getattr(movie, "get_video_length", None) or getattr(movie, "getVideoLength", None)
            try:
                self.intro_duration = float(get_length()) if get_length else 0.0
            except Exception:
                self.intro_duration = 0.0
            self.intro_started_at = self.elapsed_time

            self.intro_skip_button = DirectButton(
                parent=self.aspect2d,
                text="SKIP  >",
                text_scale=0.034,
                text_fg=(0.94, 0.97, 0.97, 1),
                text_pos=(0, -0.012),
                frameSize=(-0.16, 0.16, -0.055, 0.055),
                frameColor=(0.025, 0.07, 0.085, 0.82),
                relief=1,
                pos=(aspect - 0.22, 0, 0.87),
                scale=1,
                command=self._finish_intro,
                pressEffect=True,
            )
            self.accept("escape", self._finish_intro)
            self.taskMgr.doMethodLater(0.15, self._watch_intro, "dtge-watch-intro")
            return True
        except Exception as exc:
            print("CSMobile intro could not be started:", exc)
            self._release_intro()
            return False

    def _watch_intro(self, task):
        if self.intro_texture is None:
            return task.done
        if self.elapsed_time - self.intro_started_at < 0.75:
            return task.cont
        movie = self.intro_texture
        try:
            get_time = getattr(movie, "get_time", None) or getattr(movie, "getTime", None)
            movie_time = float(get_time()) if get_time else 0.0
        except Exception:
            movie_time = 0.0
        if self.intro_duration > 0.0 and movie_time >= self.intro_duration - 0.08:
            self._finish_intro()
            return task.done

        playing_value = getattr(movie, "playing", None)
        if playing_value is None:
            is_playing = getattr(movie, "is_playing", None) or getattr(movie, "isPlaying", None)
            try:
                playing_value = bool(is_playing()) if is_playing else True
            except Exception:
                playing_value = True
        if not playing_value and (movie_time > 0.15 or self.elapsed_time - self.intro_started_at > 1.5):
            self._finish_intro()
            return task.done
        return task.cont

    def _release_intro(self):
        if self.intro_texture is not None:
            try:
                unsynchronize = getattr(self.intro_texture, "unsynchronize", None) or getattr(self.intro_texture, "unsynchronizeTo", None)
                if self.intro_audio_synced and unsynchronize is not None:
                    unsynchronize()
                self.intro_texture.stop()
            except Exception:
                pass
            self.intro_texture = None
        if self.intro_sound is not None:
            self.audio.unload(self.intro_sound)
            self.intro_sound = None
        if self.intro_card is not None:
            self.intro_card.removeNode()
            self.intro_card = None
        if self.intro_skip_button is not None:
            self.intro_skip_button.destroy()
            self.intro_skip_button = None

    def _finish_intro(self):
        self.taskMgr.remove("dtge-watch-intro")
        self.ignore("escape")
        self._release_intro()
        self._show_main_menu()

    def _show_main_menu(self):
        self.scenes.set_active("menu")
        for collection in (self.menu_ui, self.settings_ui, self.profile_ui):
            for item in collection:
                item.hide()
        for item in self.menu_ui:
            item.show()

    def _setup_lighting(self):
        ambient = AmbientLight("menu-ambient")
        ambient.setColor(Vec4(0.72, 0.76, 0.78, 1))
        self.render.setLight(self.render.attachNewNode(ambient))
        key = DirectionalLight("menu-key")
        key.setColor(Vec4(1.25, 1.12, 0.88, 1))
        key_node = self.render.attachNewNode(key)
        key_node.setHpr(-32, -48, 0)
        self.render.setLight(key_node)
        fill = PointLight("menu-fill")
        fill.setColor(Vec4(0.34, 0.55, 0.72, 1))
        fill_node = self.render.attachNewNode(fill)
        fill_node.setPos(-3.2, -2.0, 4.8)
        self.render.setLight(fill_node)
        rim = PointLight("menu-rim")
        rim.setColor(Vec4(0.85, 0.48, 0.20, 1))
        rim_node = self.render.attachNewNode(rim)
        rim_node.setPos(3.0, 2.8, 4.2)
        self.render.setLight(rim_node)

    def _box(self, parent, name, pos, scale, color, hpr=(0, 0, 0)):
        node = self.loader.loadModel("models/box")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setHpr(*hpr)
        node.setTextureOff(1)
        node.setColor(*color)
        node.setTwoSided(True)
        return node

    def _sphere(self, parent, name, pos, scale, color):
        node = self.loader.loadModel("models/misc/sphere")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setTextureOff(1)
        node.setColor(*color)
        node.setTwoSided(True)
        return node

    def _build_environment(self):
        self._box(self.menu_root, "stage-floor", (0, 0, -0.22), (14, 14, 0.22), (0.105, 0.145, 0.15, 1))
        self._box(self.menu_root, "rear-wall", (0, 4.3, 3.0), (8, 0.22, 3.2), (0.075, 0.105, 0.11, 1))
        self._box(self.menu_root, "left-wall", (-5.2, 0.8, 2.2), (0.22, 3.4, 2.4), (0.09, 0.13, 0.14, 1))
        self._box(self.menu_root, "right-wall", (5.2, 0.8, 2.2), (0.22, 3.4, 2.4), (0.09, 0.13, 0.14, 1))
        for x in (-4.2, -2.8, 2.8, 4.2):
            self._box(self.menu_root, "wall-panel", (x, 4.03, 2.7), (0.42, 0.08, 2.1), (0.13, 0.18, 0.18, 1))
        self._box(self.menu_root, "hero-platform", (0.75, 0.15, 0.02), (1.55, 1.35, 0.10), (0.12, 0.17, 0.19, 1))
        self._box(self.menu_root, "platform-edge", (0.75, -0.02, 0.13), (1.58, 0.025, 0.025), (0.86, 0.57, 0.25, 1))
        for x in (-3.7, 3.7):
            self._box(self.menu_root, "floor-light", (x, -0.2, 0.015), (0.035, 5.2, 0.012), (0.88, 0.57, 0.24, 1))
        for x in (-4.2, 4.2):
            self._box(self.menu_root, "vertical-light", (x, 3.78, 2.65), (0.035, 0.025, 2.35), (0.55, 0.66, 0.68, 1))
        for x in (-2.0, 2.0):
            self._box(self.menu_root, "wall-inset", (x, 4.02, 1.35), (0.72, 0.04, 0.055), (0.82, 0.54, 0.23, 1))

    def _build_character(self):
        root = self.menu_root.attachNewNode("menu-character")
        # Prefer the Blender-authored hero when its optional BAM export exists.
        # The procedural character below remains the fallback for clean checkouts.
        try:
            model_path = self.assets.path("models/characters/csmobile_hero.bam")
            if model_path.is_file():
                model = self.loader.loadModel(self.assets.panda_path("models/characters/csmobile_hero.bam"))
                if not model.isEmpty():
                    model.reparentTo(self.menu_root)
                    model.setName("menu-character-blender")
                    model.setPos(0.75, 0.15, 0)
                    model.setScale(1.0)
                    return model
        except Exception as exc:
            print("CSMobile Blender hero unavailable; using procedural fallback:", exc)
        cloth = (0.20, 0.27, 0.25, 1)
        dark = (0.075, 0.10, 0.105, 1)
        trim = (0.48, 0.43, 0.31, 1)
        skin = (0.56, 0.43, 0.33, 1)
        self._box(root, "torso", (0, 0, 1.62), (0.47, 0.30, 0.66), cloth)
        self._box(root, "vest-front", (0, -0.315, 1.68), (0.34, 0.045, 0.43), dark)
        self._box(root, "belt", (0, -0.01, 1.12), (0.43, 0.32, 0.09), trim)
        self._sphere(root, "neck", (0, 0, 2.27), (0.16, 0.15, 0.17), skin)
        self._sphere(root, "head", (0, -0.015, 2.52), (0.27, 0.25, 0.34), skin)
        for side in (-1, 1):
            self._sphere(root, "eye", (side * 0.095, -0.252, 2.56), (0.027, 0.018, 0.022), (0.055, 0.065, 0.065, 1))
        self._box(root, "helmet-band", (0, -0.245, 2.70), (0.27, 0.025, 0.045), trim)
        self._sphere(root, "helmet", (0, 0.015, 2.75), (0.31, 0.29, 0.17), dark)
        for side in (-1, 1):
            self._sphere(root, "shoulder", (side * 0.53, 0, 2.03), (0.22, 0.25, 0.22), dark)
            self._box(root, "upper-arm", (side * 0.62, -0.01, 1.73), (0.17, 0.19, 0.39), cloth)
            self._sphere(root, "glove", (side * 0.66, -0.02, 1.31), (0.16, 0.16, 0.15), dark)
            self._box(root, "thigh", (side * 0.23, 0.015, 0.83), (0.20, 0.23, 0.43), dark)
            self._box(root, "boot", (side * 0.23, -0.12, 0.18), (0.22, 0.36, 0.15), trim)
        self._box(root, "backpack", (0, 0.34, 1.73), (0.34, 0.20, 0.48), dark)
        for side in (-1, 1):
            self._box(root, "vest-pouch", (side * 0.22, -0.37, 1.55), (0.12, 0.045, 0.16), trim)
        root.setPos(0.75, 0.15, 0)
        return root

    def _label(self, text, pos, scale, color, align=TextNode.ALeft):
        item = OnscreenText(text=text, pos=pos, scale=scale, fg=color, align=align, mayChange=False)
        self.menu_ui.append(item)
        return item

    def _build_interface(self):
        panel = DirectFrame(
            parent=self.aspect2d,
            frameColor=(0.025, 0.045, 0.060, 0.92),
            frameSize=(-0.30, 0.30, -0.54, 0.54),
            pos=(-0.82, 0, -0.34),
            relief=1,
        )
        self.menu_ui.append(panel)
        self._label("CSMOBILE", (-1.22, 0.88), 0.075, (0.96, 0.72, 0.36, 1))
        self._label("DTGE  /  MOBILE ARENA", (-1.215, 0.81), 0.025, (0.68, 0.77, 0.82, 1))
        self._label("ENTER THE TRAINING ARENA", (-1.22, 0.23), 0.043, (0.96, 0.97, 0.98, 1))
        self._label("FIRST-PERSON EXPERIENCE  /  DTGE 0.3", (-1.21, 0.16), 0.022, (0.68, 0.76, 0.79, 1))
        self._label("MAIN MENU", (-1.20, -0.015), 0.021, (0.86, 0.65, 0.34, 1))
        button_common = {
            "scale": 1,
            "text_scale": 0.042,
            "text_fg": (0.94, 0.95, 0.95, 1),
            "text_pos": (0, -0.012),
            "frameSize": (-0.21, 0.21, -0.055, 0.055),
            "frameColor": (0.10, 0.16, 0.19, 0.98),
            "relief": 1,
            "pressEffect": True,
        }
        play = DirectButton(
            text="PLAY", pos=(-0.91, 0, -0.13), command=self._start_game,
            frameColor=(0.78, 0.49, 0.20, 1), text_fg=(0.045, 0.065, 0.075, 1),
            **{k: v for k, v in button_common.items() if k not in ("frameColor", "text_fg")},
        )
        settings = DirectButton(text="SETTINGS", pos=(-0.91, 0, -0.29), command=self._open_settings, **button_common)
        profile = DirectButton(text="PROFILE", pos=(-0.91, 0, -0.45), command=self._open_profile, **button_common)
        self.menu_ui.extend([play, settings, profile])
        self._label("CSMOBILE  |  INDEPENDENT PROJECT", (-1.22, -0.93), 0.020, (0.54, 0.63, 0.67, 1))
        self._label("DTGE 0.3  |  PANDA3D", (1.22, -0.93), 0.020, (0.54, 0.63, 0.67, 1), TextNode.ARight)

    def _screen_label(self, collection, text, pos, scale, color, align=TextNode.ACenter):
        item = OnscreenText(
            text=text,
            pos=pos,
            scale=scale,
            fg=color,
            align=align,
            mayChange=True,
            parent=self.aspect2d,
        )
        collection.append(item)
        return item

    def _screen_button(self, collection, label, pos, command, accent=False):
        color = (0.73, 0.48, 0.20, 0.98) if accent else (0.075, 0.13, 0.16, 0.97)
        text_color = (0.035, 0.06, 0.07, 1) if accent else (0.93, 0.96, 0.96, 1)
        item = DirectButton(
            parent=self.aspect2d,
            text=label,
            text_scale=0.034,
            text_fg=text_color,
            text_pos=(0, -0.012),
            frameSize=(-0.23, 0.23, -0.055, 0.055),
            frameColor=color,
            relief=1,
            pos=pos,
            scale=1,
            command=command,
            pressEffect=True,
        )
        collection.append(item)
        return item

    def _build_settings_panel(self):
        panel = DirectFrame(
            parent=self.aspect2d,
            frameColor=(0.018, 0.035, 0.047, 0.97),
            frameSize=(-0.67, 0.67, -0.64, 0.64),
            pos=(0, 0, 0),
            relief=1,
        )
        self.settings_ui.append(panel)
        self._screen_label(self.settings_ui, "GAME SETTINGS", (0, 0.47), 0.060, (0.96, 0.72, 0.36, 1))
        self.quality_label = self._screen_label(
            self.settings_ui, "GRAPHICS QUALITY", (0, 0.30), 0.028, (0.90, 0.94, 0.95, 1)
        )
        self._screen_button(self.settings_ui, "LOW", (-0.39, 0, 0.15), lambda: self._set_quality(0))
        self._screen_button(self.settings_ui, "BALANCED", (0, 0, 0.15), lambda: self._set_quality(1))
        self._screen_button(self.settings_ui, "HIGH", (0.39, 0, 0.15), lambda: self._set_quality(2))
        self.fps_label = self._screen_label(self.settings_ui, "", (0, -0.02), 0.026, (0.70, 0.82, 0.84, 1))
        self._screen_button(self.settings_ui, "TOGGLE FPS", (0, 0, -0.13), self._toggle_fps)
        self.adaptive_label = self._screen_label(self.settings_ui, "", (0, -0.25), 0.026, (0.70, 0.82, 0.84, 1))
        self._screen_button(self.settings_ui, "ADAPTIVE QUALITY", (0, 0, -0.36), self._toggle_adaptive)
        rt_status = self.rt.status
        rt_text = "RAY TRACING: AVAILABLE" if rt_status.available else "RAY TRACING: NOT AVAILABLE IN CURRENT RENDERER"
        self.rt_label = self._screen_label(self.settings_ui, rt_text, (0, -0.49), 0.018, (0.60, 0.72, 0.75, 1))
        self._screen_button(self.settings_ui, "BACK", (0, 0, -0.57), self._close_settings)
        for item in self.settings_ui:
            item.hide()
        self._refresh_settings_labels()

    def _refresh_settings_labels(self):
        quality = ("LOW", "BALANCED", "HIGH")[self.optimizer.quality_level]
        self.quality_label.setText("GRAPHICS QUALITY: " + quality)
        self.fps_label.setText("FPS COUNTER: " + ("ON" if self.graphics.show_fps else "OFF"))
        self.adaptive_label.setText("ADAPTIVE QUALITY: " + ("ON" if self.optimizer.adaptive else "OFF"))

    def _open_settings(self):
        for item in self.menu_ui:
            item.hide()
        for item in self.profile_ui:
            item.hide()
        self._refresh_settings_labels()
        for item in self.settings_ui:
            item.show()

    def _close_settings(self):
        for item in self.settings_ui:
            item.hide()
        for item in self.menu_ui:
            item.show()

    def _set_quality(self, level: int):
        self.optimizer.set_quality_level(level)
        self.graphics.quality_level = int(level)
        self.save_profile()
        self._refresh_settings_labels()

    def _toggle_fps(self):
        self.graphics.show_fps = not self.graphics.show_fps
        self.setFrameRateMeter(self.graphics.show_fps)
        self.save_profile()
        self._refresh_settings_labels()

    def _toggle_adaptive(self):
        self.optimizer.adaptive = not self.optimizer.adaptive
        self.graphics.adaptive_quality = self.optimizer.adaptive
        self.save_profile()
        self._refresh_settings_labels()

    def _build_profile_panel(self):
        panel = DirectFrame(
            parent=self.aspect2d,
            frameColor=(0.018, 0.035, 0.047, 0.97),
            frameSize=(-0.62, 0.62, -0.53, 0.53),
            pos=(0, 0, 0),
            relief=1,
        )
        self.profile_ui.append(panel)
        self._screen_label(self.profile_ui, "PLAYER PROFILE", (0, 0.36), 0.060, (0.96, 0.72, 0.36, 1))
        self.profile_name_label = self._screen_label(self.profile_ui, "", (0, 0.18), 0.036, (0.92, 0.95, 0.95, 1))
        self.profile_best_label = self._screen_label(self.profile_ui, "", (0, 0.04), 0.030, (0.18, 0.78, 0.76, 1))
        self.profile_totals_label = self._screen_label(self.profile_ui, "", (0, -0.08), 0.026, (0.70, 0.82, 0.84, 1))
        self.profile_runs_label = self._screen_label(self.profile_ui, "", (0, -0.18), 0.026, (0.70, 0.82, 0.84, 1))
        self._screen_button(self.profile_ui, "BACK", (0, 0, -0.38), self._close_profile)
        for item in self.profile_ui:
            item.hide()

    def _open_profile(self):
        profile = self.profile_data
        for item in self.menu_ui:
            item.hide()
        for item in self.settings_ui:
            item.hide()
        self.profile_name_label.setText("PLAYER: " + profile["player_name"])
        self.profile_best_label.setText("BEST SCORE: %05d" % profile["best_score"])
        self.profile_totals_label.setText("TOTAL SCORE: %07d" % profile["total_score"])
        self.profile_runs_label.setText(
            "COMPLETED: %d    INCOMPLETE: %d"
            % (profile["completed_sessions"], profile["failed_sessions"])
        )
        for item in self.profile_ui:
            item.show()

    def _close_profile(self):
        for item in self.profile_ui:
            item.hide()
        for item in self.menu_ui:
            item.show()

    def _build_logo(self):
        if self.win is None:
            return
        logo_path = self.assets.path("logo.png")
        if not logo_path.is_file():
            return
        try:
            logo = OnscreenImage(
                image=self.assets.panda_path("logo.png"),
                pos=(-1.02, 0, 0.63),
                scale=(0.19, 1, 0.19),
                parent=self.aspect2d,
            )
            logo.setTransparency(TransparencyAttrib.MAlpha)
            self.menu_ui.append(logo)
        except Exception as exc:
            print("CSMobile logo could not be loaded:", exc)

    def _show_notice(self, message):
        self._label(message, (-0.15, -0.72), 0.025, (0.96, 0.80, 0.48, 1), TextNode.ACenter)

    def _start_game(self):
        if self.game:
            return
        self.menu_root.hide()
        for item in self.menu_ui:
            item.hide()
        self.taskMgr.remove("csmobile-menu-animation")
        self.game = CSMobileGame(self)
        self.scenes.set_active("gameplay")

    def _return_to_menu(self):
        if not self.game:
            return
        self.game.destroy()
        self.game = None
        self.scenes.set_active("menu")
        for item in self.menu_ui:
            item.show()
        if self.camLens is not None:
            self.camLens.setFov(40)
            self.camLens.setNearFar(0.1, 1000.0)
        self.camera.setPos(0, -10.5, 3.05)
        self.camera.lookAt(0.25, 0.1, 1.55)
        self.taskMgr.add(self._animate_scene, "csmobile-menu-animation")

    def _animate_scene(self, task):
        self.elapsed += min(self.delta_time, 0.05)
        self.character.setH(math.sin(self.elapsed * 0.38) * 5.0)
        self.character.setZ(math.sin(self.elapsed * 1.2) * 0.018)
        self.camera.setPos(0.75 + math.sin(self.elapsed * 0.035) * 0.22, -10.0, 3.15)
        self.camera.lookAt(0.75, 0.15, 1.42)
        return task.cont


if __name__ == "__main__":
    CSMobileScene().run()
