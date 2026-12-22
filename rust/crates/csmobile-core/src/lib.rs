//! Platform-independent gameplay rules for CSMobile.
//!
//! Rendering, windowing, input devices, and Android integration live in the
//! client crate. This crate keeps round/session rules deterministic and easy
//! to test on every target.

/// The timing and goal for one training round.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct RoundSpec {
    pub duration_secs: f32,
    pub target_goal: u32,
}

impl RoundSpec {
    pub const fn new(duration_secs: f32, target_goal: u32) -> Self {
        Self {
            duration_secs,
            target_goal,
        }
    }
}

/// High-level state of a training session.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SessionState {
    Ready,
    Active,
    Intermission,
    Won,
    Failed,
}

/// Read-only snapshot for HUD, menus, telemetry, and tests.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct SessionSnapshot {
    pub state: SessionState,
    pub round_number: usize,
    pub round_count: usize,
    pub time_left: f32,
    pub tags_in_round: u32,
    pub round_goal: u32,
    pub score: u32,
    pub scans: u32,
    pub tags: u32,
    pub combo: u32,
    pub accuracy: f32,
}

/// A self-contained, deterministic session state machine.
#[derive(Clone, Debug)]
pub struct TrainingSession {
    rounds: Vec<RoundSpec>,
    intermission_secs: f32,
    combo_window_secs: f32,
    state: SessionState,
    round_index: usize,
    time_left: f32,
    tags_in_round: u32,
    score: u32,
    scans: u32,
    tags: u32,
    combo: u32,
    best_combo: u32,
    combo_remaining: f32,
    intermission_remaining: f32,
}

impl Default for TrainingSession {
    fn default() -> Self {
        Self::new(
            vec![
                RoundSpec::new(45.0, 5),
                RoundSpec::new(50.0, 7),
                RoundSpec::new(55.0, 9),
            ],
            2.5,
            2.0,
        )
        .expect("built-in CSMobile round configuration is valid")
    }
}

impl TrainingSession {
    /// Create a session with custom rounds.
    pub fn new(
        rounds: Vec<RoundSpec>,
        intermission_secs: f32,
        combo_window_secs: f32,
    ) -> Result<Self, &'static str> {
        if rounds.is_empty() {
            return Err("a training session needs at least one round");
        }
        if rounds.iter().any(|round| {
            !round.duration_secs.is_finite()
                || round.duration_secs <= 0.0
                || round.target_goal == 0
        }) {
            return Err("round duration and target goal must be positive");
        }
        if !intermission_secs.is_finite() || intermission_secs < 0.0 {
            return Err("intermission duration must be finite and non-negative");
        }
        if !combo_window_secs.is_finite() || combo_window_secs <= 0.0 {
            return Err("combo window must be finite and positive");
        }

        let time_left = rounds[0].duration_secs;
        Ok(Self {
            rounds,
            intermission_secs,
            combo_window_secs,
            state: SessionState::Ready,
            round_index: 0,
            time_left,
            tags_in_round: 0,
            score: 0,
            scans: 0,
            tags: 0,
            combo: 0,
            best_combo: 0,
            combo_remaining: 0.0,
            intermission_remaining: 0.0,
        })
    }

    pub fn state(&self) -> SessionState {
        self.state
    }

    pub fn start(&mut self) {
        if self.state == SessionState::Ready {
            self.state = SessionState::Active;
        }
    }

    /// Record an attempted scan. Returns false outside an active round.
    pub fn record_scan(&mut self) -> bool {
        if self.state != SessionState::Active {
            return false;
        }
        self.scans = self.scans.saturating_add(1);
        true
    }

    /// Register a found training target and return the points awarded.
    pub fn record_tag(&mut self) -> u32 {
        if self.state != SessionState::Active {
            return 0;
        }

        self.tags = self.tags.saturating_add(1);
        self.tags_in_round = self.tags_in_round.saturating_add(1);
        self.combo = if self.combo_remaining > 0.0 {
            self.combo.saturating_add(1)
        } else {
            1
        };
        self.combo_remaining = self.combo_window_secs;
        self.best_combo = self.best_combo.max(self.combo);

        let points = 100 + self.combo.saturating_sub(1).min(4) * 25;
        self.score = self.score.saturating_add(points);

        if self.tags_in_round >= self.current_round().target_goal {
            if self.round_index + 1 >= self.rounds.len() {
                self.state = SessionState::Won;
            } else {
                self.state = SessionState::Intermission;
                self.intermission_remaining = self.intermission_secs;
            }
        }

        points
    }

    /// Advance timers. A single frame is capped to avoid large time jumps.
    pub fn update(&mut self, delta_secs: f32) -> SessionSnapshot {
        let dt = if delta_secs.is_finite() {
            delta_secs.clamp(0.0, 0.25)
        } else {
            0.0
        };

        match self.state {
            SessionState::Active => {
                self.time_left = (self.time_left - dt).max(0.0);
                self.combo_remaining = (self.combo_remaining - dt).max(0.0);
                if self.combo_remaining == 0.0 {
                    self.combo = 0;
                }
                if self.time_left <= 0.0 {
                    self.state = SessionState::Failed;
                }
            }
            SessionState::Intermission => {
                self.intermission_remaining =
                    (self.intermission_remaining - dt).max(0.0);
                if self.intermission_remaining <= 0.0 {
                    self.round_index += 1;
                    self.tags_in_round = 0;
                    self.time_left = self.current_round().duration_secs;
                    self.state = SessionState::Active;
                    self.combo = 0;
                    self.combo_remaining = 0.0;
                }
            }
            SessionState::Ready | SessionState::Won | SessionState::Failed => {}
        }

        self.snapshot()
    }

    pub fn snapshot(&self) -> SessionSnapshot {
        let accuracy = if self.scans == 0 {
            0.0
        } else {
            self.tags as f32 / self.scans as f32 * 100.0
        };

        SessionSnapshot {
            state: self.state,
            round_number: self.round_index + 1,
            round_count: self.rounds.len(),
            time_left: self.time_left,
            tags_in_round: self.tags_in_round,
            round_goal: self.current_round().target_goal,
            score: self.score,
            scans: self.scans,
            tags: self.tags,
            combo: self.combo,
            accuracy,
        }
    }

    fn current_round(&self) -> RoundSpec {
        self.rounds[self.round_index.min(self.rounds.len() - 1)]
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn scans_are_counted_only_during_active_rounds() {
        let mut session = TrainingSession::default();
        assert!(!session.record_scan());
        session.start();
        assert!(session.record_scan());
        assert_eq!(session.snapshot().scans, 1);
    }

    #[test]
    fn combo_awards_increasing_points() {
        let mut session = TrainingSession::new(
            vec![RoundSpec::new(30.0, 5)],
            0.0,
            2.0,
        )
        .unwrap();
        session.start();

        assert_eq!(session.record_tag(), 100);
        assert_eq!(session.record_tag(), 125);
        assert_eq!(session.record_tag(), 150);
        assert_eq!(session.snapshot().combo, 3);
    }

    #[test]
    fn completed_round_enters_intermission_then_advances() {
        let mut session = TrainingSession::new(
            vec![RoundSpec::new(20.0, 1), RoundSpec::new(25.0, 2)],
            0.5,
            2.0,
        )
        .unwrap();
        session.start();

        assert_eq!(session.record_tag(), 100);
        assert_eq!(session.state(), SessionState::Intermission);

        session.update(0.25);
        assert_eq!(session.state(), SessionState::Intermission);
        let snapshot = session.update(0.25);
        assert_eq!(snapshot.state, SessionState::Active);
        assert_eq!(snapshot.round_number, 2);
        assert_eq!(snapshot.round_goal, 2);
        assert_eq!(snapshot.time_left, 25.0);
    }

    #[test]
    fn timer_expiration_fails_the_session() {
        let mut session =
            TrainingSession::new(vec![RoundSpec::new(0.1, 1)], 0.0, 2.0).unwrap();
        session.start();

        let snapshot = session.update(1.0);
        assert_eq!(snapshot.state, SessionState::Failed);
        assert_eq!(snapshot.time_left, 0.0);
    }

    #[test]
    fn final_round_completion_wins_the_session() {
        let mut session =
            TrainingSession::new(vec![RoundSpec::new(10.0, 1)], 0.0, 2.0).unwrap();
        session.start();

        assert_eq!(session.record_tag(), 100);
        assert_eq!(session.state(), SessionState::Won);
    }

    #[test]
    fn rejects_invalid_round_configuration() {
        assert!(TrainingSession::new(vec![], 0.0, 1.0).is_err());
        assert!(
            TrainingSession::new(vec![RoundSpec::new(0.0, 1)], 0.0, 1.0).is_err()
        );
    }
}
