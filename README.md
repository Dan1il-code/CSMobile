# CSMobile

**CSMobile** — независимый проект мобильной 3D-игры с оригинальными персонажами и интерфейсом.

## Технологии и структура
- Python 3.13 и Panda3D 1.11.
- `main.py` — точка входа нативного приложения.
- `engine/dtge/` — DTGE 0.4.0 runtime и системы движка.
- `engine/gameplay.py` — игровая арена, тренировочные дроны и сенсорное управление.
- `models/` — модели и лицензированные игровые ресурсы.
- `apks/` — место для реально собранного APK.
- `web/` — необязательный HTML-прототип.

## Запуск на компьютере
```bat
py -3.13 -m pip install --pre -r requirements.txt
py -3.13 main.py
```

## DTGE 0.4.0 — Dan1il Team Game Engine

DTGE — собственный Python runtime-слой поверх Panda3D. 3D-рендеринг в этой версии по-прежнему выполняет Panda3D.

### Подсистемы
- `DTGEApplication`, `DTGEConfig` — runtime и единый цикл обновления.
- `DTGEClock`, `FixedStepClock` — delta time и фиксированный шаг симуляции.
- `DTGEInput` — единый ввод.
- `FirstPersonCamera` — FPS-камера.
- `CollisionWorld`, `EntityRegistry` — столкновения и сущности.
- `DTGESceneManager` — жизненный цикл сцен.
- `DTGEAudioManager` — аудиоресурсы.
- `AssetManager` — безопасные пути к ресурсам.
- `DTGEOptimizer` — FPS/frame-time мониторинг и адаптивный уровень качества 0–2.
- `DTGEGraphicsSettings` — профили производительности, баланса и качества.
- `dtge.rt` — API проверки поддержки аппаратной трассировки лучей.

### Пример
```python
from engine import dtge

app = dtge.DTGEApplication(
    dtge.DTGEConfig(target_fps=60, adaptive_quality=True)
)
status = app.rt.status
print(status.available, status.backend, status.vendor, status.reason)

# Попытка включить RT безопасно вернёт False, если renderer его не поддерживает.
if app.rt.is_supported():
    app.rt.enable()

app.optimizer.add_quality_listener(
    lambda level: print("DTGE quality:", level)
)
```

### Ray Tracing: ограничения
В 0.4.0 `dtge.rt` — интерфейс возможностей, а не готовый DXR/Vulkan-RT renderer. Наличие видеокарты NVIDIA RTX или AMD Radeon RX само по себе не доказывает, что активный renderer подключает нужный API. Стандартный Panda3D OpenGL/OpenGL ES путь не предоставляет готовый аппаратный RT pipeline. Поэтому движок не рисует фиктивный переключатель: он сообщает фактическую доступность и причину. Полноценный RT потребует отдельной интеграции DXR или Vulkan Ray Tracing и проверки на совместимом настольном GPU. Android GLES в этой версии остаётся без аппаратного RT.

### Оптимизация
Оптимизатор анализирует скользящее окно времени кадра, рассчитывает FPS и средний frame time, отмечает просадки и может менять уровень качества 0–2. Он не меняет сцену самовольно: приложение подключает свои обработчики и решает, какие эффекты или дальности отображения масштабировать. Это позволяет не ломать игровые сцены автоматическими изменениями.

## Android build
Сборка ориентирована на `arm64-v8a` и требует Python 3.13, Panda3D Android wheel/toolchain, Android SDK/NDK, JDK и Bundletool. Запустите `build.bat` в Windows после настройки окружения. APK считается готовым только после успешной сборки и проверки на устройстве.

Используйте собственные ресурсы или материалы с лицензией, допускающей их распространение. CSMobile — независимый проект.
