"""Frame timing services for DTGE."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class ClockSnapshot:
    """Timing values for one rendered frame."""
    delta_time: float
    elapsed_time: float
    fps: float
    frame_index: int


class DTGEClock:
    """Clamp frame spikes and provide stable timing values."""

    def __init__(self, max_delta: float = 0.1) -> None:
        self.max_delta = max(0.001, float(max_delta))
        self.elapsed_time = 0.0
        self.delta_time = 0.0
        self.fps = 0.0
        self.frame_index = 0
        self._fps_time = 0.0
        self._fps_frames = 0

    def tick(self, raw_delta: float) -> ClockSnapshot:
        delta = min(max(float(raw_delta), 0.0), self.max_delta)
        self.delta_time = delta
        self.elapsed_time += delta
        self.frame_index += 1
        self._fps_time += delta
        self._fps_frames += 1
        if self._fps_time >= 0.5:
            self.fps = self._fps_frames / max(self._fps_time, 1e-6)
            self._fps_time = 0.0
            self._fps_frames = 0
        return ClockSnapshot(self.delta_time, self.elapsed_time, self.fps, self.frame_index)


class FixedStepClock:
    """Run simulation callbacks at a fixed interval with a catch-up limit."""

    def __init__(self, step: float = 1.0 / 60.0, max_steps: int = 5) -> None:
        self.step = max(1e-5, float(step))
        self.max_steps = max(1, int(max_steps))
        self.accumulator = 0.0
        self.simulation_time = 0.0

    def advance(self, delta_time: float, callback: Callable[[float], None]) -> int:
        self.accumulator += min(max(float(delta_time), 0.0), self.step * self.max_steps)
        steps = 0
        while self.accumulator >= self.step and steps < self.max_steps:
            callback(self.step)
            self.accumulator -= self.step
            self.simulation_time += self.step
            steps += 1
        if steps == self.max_steps and self.accumulator >= self.step:
            self.accumulator = 0.0
        return steps
