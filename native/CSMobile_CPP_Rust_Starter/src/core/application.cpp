#include "csmobile/core/application.hpp"
#include "csmobile/core/game_state.hpp"
#include "csmobile/platform/platform_info.hpp"
#include <iostream>
namespace csmobile {
Application::Application() : title_("CSMobile") {}
int Application::run() {
 GameState state;
 std::cout << "=== " << title_ << " " << CSMOBILE_VERSION << " ===\n";
 std::cout << "Platform: " << platform::name() << "\n";
 if (!state.transition(GamePhase::MainMenu)) return 1;
 std::cout << "DTGE core initialized. Main menu placeholder is ready.\n";
 return 0;
}
const std::string& Application::title() const noexcept { return title_; }
}