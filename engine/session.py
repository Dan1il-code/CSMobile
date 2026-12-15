"""Round-based arcade training session state."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RoundSpec:
    duration: float
    target_goal: int


@dataclass(frozen=True)
class SessionSnapshot:
    state: str
    round_number: int
    round_count: int
    time_left: float
    hits_in_round: int
    round_goal: int
    score: int
    shots: int
    hits: int
    combo: int
    accuracy: float


class TrainingSession:
    """Three-round timed target-tag challenge with score and combo tracking."""

    DEFAULT_ROUNDS = (
        RoundSpec(duration=45.0, target_goal=5),
        RoundSpec(duration=50.0, target_goal=7),
        RoundSpec(duration=55.0, target_goal=9),
    )

    def __init__(self, rounds=None, intermission: float = 2.5,
                 combo_window: float = 2.0) -> None:
        self.rounds = tuple(rounds or self.DEFAULT_ROUNDS)
        if not self.rounds:
            raise ValueError("A training session needs at least one round")
        if any(r.duration <= 0 or r.target_goal <= 0 for r in self.rounds):
            raise ValueError("Round duration and target goal must be positive")
        self.intermission_duration = max(0.0, float(intermission))
        self.combo_window = max(0.1, float(combo_window))
        self.reset()

    def reset(self) -> None:
        self.state = "ready"
        self.round_index = 0
        self.time_left = self.rounds[0].duration
        self.hits_in_round = 0
        self.score = 0
        self.shots = 0
        self.hits = 0
        self.combo = 0
        self.best_combo = 0
        self.combo_remaining = 0.0
        self.intermission_left = 0.0

    @property
    def round_number(self) -> int:
        return min(self.round_index + 1, len(self.rounds))

    @property
    def current_round(self) -> RoundSpec:
        return self.rounds[min(self.round_index, len(self.rounds) - 1)]

    @property
    def accuracy(self) -> float:
        return (self.hits / self.shots * 100.0) if self.shots else 0.0

    def start(self) -> None:
        if self.state == "ready":
            self.state = "active"

    def record_shot(self) -> bool:
        if self.state != "active":
            return False
        self.shots += 1
        return True

    def record_hit(self) -> int:
        if self.state != "active":
            return 0
        self.hits += 1
        self.hits_in_round += 1
        self.combo = self.combo + 1 if self.combo_remaining > 0 else 1
        self.combo_remaining = self.combo_window
        self.best_combo = max(self.best_combo, self.combo)
        points = 100 + min(self.combo - 1, 4) * 25
        self.score += points

        if self.hits_in_round >= self.current_round.target_goal:
            if self.round_index + 1 >= len(self.rounds):
                self.state = "won"
            else:
                self.state = "intermission"
                self.intermission_left = self.intermission_duration
        return points

    def update(self, delta_time: float) -> SessionSnapshot:
        dt = min(max(float(delta_time), 0.0), 0.25)
        if self.state == "active":
            self.time_left = max(0.0, self.time_left - dt)
            self.combo_remaining = max(0.0, self.combo_remaining - dt)
            if self.combo_remaining == 0.0:
                self.combo = 0
            if self.time_left <= 0.0:
                self.state = "failed"
        elif self.state == "intermission":
            self.intermission_left = max(0.0, self.intermission_left - dt)
            if self.intermission_left <= 0.0:
                self.round_index += 1
                self.hits_in_round = 0
                self.time_left = self.current_round.duration
                self.state = "active"
                self.combo = 0
                self.combo_remaining = 0.0
        return self.snapshot()

    def snapshot(self) -> SessionSnapshot:
        return SessionSnapshot(
            state=self.state,
            round_number=self.round_number,
            round_count=len(self.rounds),
            time_left=self.time_left,
            hits_in_round=self.hits_in_round,
            round_goal=self.current_round.target_goal,
            score=self.score,
            shots=self.shots,
            hits=self.hits,
            combo=self.combo,
            accuracy=self.accuracy,
        )
