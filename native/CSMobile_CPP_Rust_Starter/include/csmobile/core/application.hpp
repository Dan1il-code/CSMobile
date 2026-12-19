#pragma once
#include <string>
namespace csmobile {
class Application {
public:
 Application();
 int run();
 const std::string& title() const noexcept;
private:
 std::string title_;
};
}