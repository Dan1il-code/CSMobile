#include "csmobile/core/game_state.hpp"
#include <cassert>
int main() {
 csmobile::GameState s;
 assert(s.phase() == csmobile::GamePhase::Boot);
 assert(s.transition(csmobile::GamePhase::MainMenu));
 assert(!s.transition(csmobile::GamePhase::InGame));
 assert(s.transition(csmobile::GamePhase::Loading));
 assert(s.transition(csmobile::GamePhase::InGame));
}