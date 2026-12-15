"""Runtime performance monitoring and adaptive quality policy for DTGE."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class PerformanceSnapshot:
    fps: float
    frame_time_ms: float
    average_frame_time_ms: float
    quality_level: int
    dropped_frame: bool


class DTGEOptimizer:
    """O(1) rolling frame-time monitor with conservative quality adaptation."""

    def __init__(
        self,
        target_fps: int = 60,
        sample_window: int = 90,
        adaptive: bool = True,
        change_cooldown: float = 4.0,
    ) -> None:
        self.target_fps = max(15, int(target_fps))
        self.sample_window = max(10, int(sample_window))
        self.adaptive = bool(adaptive)
        self.change_cooldown = max(0.0, float(change_cooldown))
        self._samples: deque[float] = deque()
        self._sample_total = 0.0
        self._slow_frames = 0
        self._fast_frames = 0
        self._cooldown_left = 0.0
        self.quality_level = 2
        self._listeners: list[Callable[[int], None]] = []
        self.snapshot = PerformanceSnapshot(0.0, 0.0, 0.0, 2, False)

    def add_quality_listener(self, callback: Callable[[int], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def remove_quality_listener(self, callback: Callable[[int], None]) -> None:
        if callback in self._listeners:
            self._listeners.remove(callback)

    def set_quality_level(self, level: int) -> None:
        level = max(0, min(2, int(level)))
        if level == self.quality_level:
            return
        self.quality_level = level
        self._cooldown_left = self.change_cooldown
        for callback in tuple(self._listeners):
            try:
                callback(level)
            except Exception:
                # A scene-specific listener must not crash the engine clock.
                continue

    def update(self, delta_time: float) -> PerformanceSnapshot:
        dt = max(0.0, float(delta_time))
        if dt > 0.0:
            if len(self._samples) >= self.sample_window:
                self._sample_total -= self._samples.popleft()
            self._samples.append(dt)
            self._sample_total += dt

        average = self._sample_total / len(self._samples) if self._samples else 0.0
        frame_budget = 1.0 / self.target_fps
        self._cooldown_left = max(0.0, self._cooldown_left - dt)

        if self.adaptive and len(self._samples) == self.sample_window and self._cooldown_left <= 0.0:
            if average > frame_budget * 1.18:
                self._slow_frames += 1
                self._fast_frames = 0
            elif average < frame_budget * 0.82:
                self._fast_frames += 1
                self._slow_frames = 0
            else:
                self._slow_frames = max(0, self._slow_frames - 1)
                self._fast_frames = max(0, self._fast_frames - 1)

            if self._slow_frames >= self.sample_window:
                self.set_quality_level(self.quality_level - 1)
                self._slow_frames = 0
                self._fast_frames = 0
            elif self._fast_frames >= self.sample_window * 2:
                self.set_quality_level(self.quality_level + 1)
                self._slow_frames = 0
                self._fast_frames = 0

        self.snapshot = PerformanceSnapshot(
            fps=1.0 / average if average else 0.0,
            frame_time_ms=dt * 1000.0,
            average_frame_time_ms=average * 1000.0,
            quality_level=self.quality_level,
            dropped_frame=dt > frame_budget * 1.5,
        )
        return self.snapshot

    def reset(self) -> None:
        self._samples.clear()
        self._sample_total = 0.0
        self._slow_frames = 0
        self._fast_frames = 0
        self._cooldown_left = 0.0
