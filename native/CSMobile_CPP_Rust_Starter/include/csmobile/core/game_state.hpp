#pragma once
#include <cstdint>
namespace csmobile {
enum class GamePhase : std::uint8_t { Boot, MainMenu, Loading, InGame, ShuttingDown };
class GameState {
public:
 GamePhase phase() const noexcept;
 bool transition(GamePhase next) noexcept;
private:
 GamePhase phase_{GamePhase::Boot};
};
}