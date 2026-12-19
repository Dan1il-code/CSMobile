#include "csmobile/core/game_state.hpp"
namespace csmobile {
GamePhase GameState::phase() const noexcept { return phase_; }
bool GameState::transition(GamePhase next) noexcept {
 bool ok = (phase_ == GamePhase::Boot && next == GamePhase::MainMenu) ||
 (phase_ == GamePhase::MainMenu && (next == GamePhase::Loading || next == GamePhase::ShuttingDown)) ||
 (phase_ == GamePhase::Loading && (next == GamePhase::InGame || next == GamePhase::MainMenu)) ||
 (phase_ == GamePhase::InGame && (next == GamePhase::MainMenu || next == GamePhase::ShuttingDown));
 if (ok) phase_ = next;
 return ok;
}
}