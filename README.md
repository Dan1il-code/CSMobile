# CSMobile

**CSMobile** — независимый фанатский проект мобильного тактического экшена с оригинальными персонажами и интерфейсом, вдохновлёнными соревновательными играми.

Проект находится в разработке. Описание функций и разделов интерфейса не означает, что все игровые системы уже реализованы.

## Технологии

- **Python 3.13** — запуск приложения и логика.
- **Panda3D 1.11** — 3D-сцена и Android-сборка; настольный Python 3.13 использует development wheel из официального архива Panda3D.
- **HTML5, CSS и JavaScript** — старый необязательный web-прототип; не используется нативным приложением.

## Структура

- `main.py` — точка входа нативного приложения Panda3D; открывает отдельное окно игры, не запуская браузер.
- `web/` — необязательный HTML-прототип, который не запускается через `main.py`.
- `engine/scene.py` — нативное меню приложения и переход в игру.
- `engine/gameplay.py` — first-person арена с тремя раундами, сканированием дронов, таймером, комбо, результатами и сенсорным управлением.
- `engine/session.py` — состояние раундов, прогресс, комбо и точность сканирования.
- `models/` — папка для моделей и лицензированных игровых ресурсов.
- `apks/` — папка назначения для локально собранного APK.
- `engine/dtge/` — DTGE 0.4.0: runtime, часы кадра, ввод, FPS-камера, столкновения, реестр сущностей, управление сценами, аудио, оптимизация, профиль игрока и API графических возможностей.
- `engine/dtge/profile.py` — локальное сохранение рекордов и настроек игрока.
- `intro.mp4` — вступительное видео; файл хранится в корне проекта рядом с `main.py`, проверяется CI и включается в Android-сборку.
- `logo.png` — логотип проекта для загрузочного экрана.
- `setup.py` — конфигурация Panda3D Android build.
- `build.bat` — основной Windows-скрипт сборки Android APK.
- `build_apk.bat` — совместимый ярлык для `build.bat`.
- `requirements.txt` — зависимости настольного прототипа.

## Запуск нативного приложения на компьютере

Требуется Python 3.13.

```bat
py -3.13 -m pip install --pre -r requirements.txt
py -3.13 main.py
```

Команда `py -3.13 main.py` сразу открывает отдельное окно CSMobile на Panda3D. Локальный HTTP-сервер и браузер не используются.

## DTGE — Dan1il Team Game Engine

DTGE 0.4.0 — собственный слой игрового runtime на Python поверх Panda3D. Сейчас он предоставляет:
- `DTGEApplication` и `DTGEConfig` — базовый runtime, конфигурация приложения и единый цикл обновления.
- `DTGEClock` и `FixedStepClock` — ограничение скачков времени кадра, FPS и фиксированный шаг симуляции.
- `DTGEInput` — единое управление состояниями клавиш и одноразовыми действиями.
- `FirstPersonCamera` — камера на уровне глаз, yaw/pitch, движение и плавная анимация шага.
- `CollisionWorld` — границы игровой зоны и прямоугольные препятствия.
- `EntityRegistry` — регистрация игровых сущностей, обновление и очистка узлов.
- `DTGESceneManager` — создание, переключение и удаление игровых сцен.
- `DTGEAudioManager` — загрузка, запуск, остановка и очистка аудиоресурсов.
- `DTGEGraphicsSettings` — единое управление параметрами камеры, профилями качества и диагностикой FPS.
- `DTGEOptimizer` — мониторинг FPS и времени кадра, обнаружение просадок и адаптивный уровень качества 0–2.
- `dtge.rt` / `DTGERayTracing` — API проверки доступности аппаратной трассировки лучей и безопасного включения при наличии совместимого renderer.
- `AssetManager` — безопасное разрешение путей к ресурсам внутри папки проекта.

Это ранняя основа движка, а не отдельный графический движок с собственным рендерером: 3D-рендеринг пока выполняет Panda3D. API DTGE будет расширяться по мере разработки.

### Пример API DTGE 0.4.0

```python
from engine import dtge

app = dtge.DTGEApplication(
    dtge.DTGEConfig(target_fps=60, adaptive_quality=True)
)

status = app.rt.status
print(status.available, status.backend, status.vendor, status.reason)

# Включение вернёт False, если активный renderer не поддерживает RT.
if app.rt.is_supported():
    app.rt.enable(True)

app.optimizer.add_quality_listener(
    lambda level: print("DTGE quality:", level)
)
```

### Аппаратная трассировка лучей: ограничения

В DTGE 0.4.0 `dtge.rt` — интерфейс проверки возможностей, а не готовый DXR/Vulkan-RT renderer. Наличие NVIDIA RTX или AMD Radeon RX само по себе не означает, что активный графический backend предоставляет нужный API. Стандартный Panda3D OpenGL/OpenGL ES путь не подключает аппаратный RT pipeline. Для полноценной трассировки потребуется отдельная интеграция DXR или Vulkan Ray Tracing и проверка на совместимой настольной системе. Android GLES в этой версии аппаратный RT не поддерживает.

### Оптимизация

Оптимизатор анализирует скользящее окно времени кадра, рассчитывает FPS и средний frame time, отмечает просадки и может менять уровень качества от 0 до 2. Он не меняет сцену автоматически: приложение подключает обработчики и само определяет, какие эффекты масштабировать.

## Интро-видео

Файл `intro.mp4` хранится в корне репозитория рядом с `main.py` и включён в настройки упаковки Android. При запуске приложение воспроизводит его перед главным меню. Видео сохраняет пропорции кадра, имеет кнопку SKIP и воспроизводит звук при наличии доступного FFmpeg-декодера. Если видео не удаётся декодировать на конкретном устройстве, приложение выводит диагностическое сообщение и переходит в главное меню. Для Android необходимо проверить поддержку кодека в целевой сборке.

Для декодирования дополнительных аудио- и видеоформатов в сборку добавлен необязательный плагин Panda3D `p3ffmpeg`. Поддержка конкретного MP4-кодека и его работа на Android должны быть проверены на целевой сборке и устройстве.

Файлы в `web/` не запускаются автоматически.

## 3D-сцена Panda3D

```bat
py -3.13 main.py
```

Это запускает тот же нативный экран, который используется в приложении.

Нативная сцена включает главное меню, настройки графики, профиль игрока и трёхраундовое испытание от первого лица. Игрок исследует арену, наводит центральный маркер на летающие тренировочные дроны и сканирует их. В раундах есть таймеры, разные цели, комбо, подсчёт точности, экран победы/неудачи и повторное прохождение. На телефоне используются экранные кнопки перемещения и свайп для обзора; на компьютере — WASD, стрелки и Space для сканирования. Статическая геометрия арены объединяется перед рендерингом, а уровень качества регулирует дополнительные источники света и дальность видимости.

## Проверка кода

GitHub Actions компилирует Python 3.13, запускает 10 модульных тестов DTGE, проверяет MP4-контейнер и выполняет headless smoke-тест на Panda3D 1.11: загрузку интро, создание меню, переход в игровую сцену, сканирование тестовой цели и возврат в меню.

Локально запустить модульные тесты можно так:

```bat
py -3.13 -m unittest discover -s tests -v
```

## Сборка APK на Windows

Android-сборка Panda3D официально поддерживается в Panda3D 1.11. Сборка создаёт Android App Bundle, после чего Bundletool преобразует его в универсальный APK.

Необходимы:

1. Python 3.13.
2. Совместимый Panda3D 1.11 host build. `requirements.txt` и `build.bat` устанавливают development wheel из официального архива Panda3D; Android wheel для ABI `arm64-v8a` загружается отдельно.
3. Android SDK и NDK, настроенные через `ANDROID_SDK_ROOT` (или `ANDROID_HOME`).
4. Java JDK с командами `java` и `keytool` в PATH.
5. Интернет для загрузки Android ARM64 wheel Panda3D.
6. Google Bundletool JAR, помещённый в `tools/bundletool.jar` (скачать можно из [официального репозитория Bundletool](https://github.com/google/bundletool/releases)).

Скрипт загружает Android wheel Panda3D в `android_wheels/`, устанавливает host-инструменты, собирает `.aab` и преобразует его в универсальный `.apk`. После подготовки Android SDK/NDK и Bundletool запустите двойным щелчком:

```bat
build.bat
```

Старый файл `build_apk.bat` оставлен как совместимый запускатель.

Готовый тестовый APK будет сохранён как `dist/CSMobile.apk` и скопирован в `apks/CSMobile.apk`. Скрипт проверяет создание AAB и наличие извлечённого `universal.apk`. Скрипт создаёт локальный debug keystore при первом запуске. Не используйте этот debug-ключ как ключ публикации.

> Важно: Android-версия запускает Panda3D-интерфейс и 3D-сцену. HTML/CSS/JavaScript-файлы не используются точкой входа Android-приложения. APK запускает `main.py` и Panda3D-сцену напрямую.

## Android и совместимость

Текущая конфигурация сборки ориентирована на `arm64-v8a`. Android-сборка Panda3D требует корректно настроенных SDK/NDK и Android wheel; процесс экспериментальный и может потребовать исправлений под конкретную версию инструментов. Реальную работу нужно проверить на физическом устройстве.

Мобильный ввод обрабатывается средствами Panda3D.

## Материалы и права

Используйте собственные ресурсы или материалы с лицензией, допускающей их использование и распространение. Не добавляйте извлечённые игровые модели, текстуры, звуки или другие закрытые материалы без разрешения правообладателей.

## Дисклеймер

CSMobile — независимый проект, не связанный с Valve и не являющийся официальным продуктом Counter-Strike. Названия и товарные знаки принадлежат соответствующим правообладателям.

## Главный персонаж CSMobile

Исходный Blender-генератор персонажа находится в `tools/create_character_blender.py`. Он создаёт оригинального стилизованного персонажа с отдельными сегментами тела, костным ригом и простой idle-анимацией. Модель не содержит оружия.

Для генерации файлов установите Blender 4.x и из корня репозитория выполните:

```bash
blender --background --python tools/create_character_blender.py
```

Скрипт создаёт:
- `models/characters/csmobile_hero.blend` — редактируемая сцена Blender;
- `models/characters/csmobile_hero.glb` — экспорт модели, рига и анимации в glTF Binary;
- `models/characters/csmobile_hero.bam` — модель для Panda3D, если установлена host-зависимость `panda3d-gltf` и доступна команда `gltf2bam`.

Нативное меню сначала пытается загрузить BAM-модель, а при её отсутствии автоматически использует процедурного персонажа. Это сохраняет запуск игры в чистом checkout и не делает Blender обязательным для сборки.

## Contributors

- **Project creator** — project direction, design decisions, development and testing.
- [**RalseiFan67**](https://github.com/RalseiFan67) — team contributor; development.
- **ChatGPT (OpenAI)** — AI-assisted coding, debugging, architecture suggestions, and documentation.
- **Claude #1 (Dan1il's Claude)** — AI-assisted coding, implementation, and code review.
- **Claude #2 (RalseiFan67's Claude)** — AI-assisted coding, implementation, and code review.
- **Kimi (MoonshotAI)** - AI-assisted coding.

## Team workflow

- Discuss larger changes before implementation.
- Develop substantial features in separate branches.
- Submit changes through Pull Requests for review.
- Keep `main` stable; merge changes after review and testing.
- Test the game after integrating changes, especially before preparing an Android build.



## AI-assisted development workflow

This project may be developed with help from three separate AI assistants. The two Claude sessions belong to different people and must never be treated as one shared assistant or one shared work session:

| Label | Who uses it | Role |
|---|---|---|
| **ChatGPT** | Project owner (Dan1il) | Main coordinator: helps plan architecture, split tasks, review changes, debug integration issues, and maintain project documentation. |
| **Claude #1 — Dan1il's Claude** | Dan1il | Implements tasks explicitly assigned to Claude #1, analyzes code, and reports changed files and test results. |
| **Claude #2 — RalseiFan67's Claude** | RalseiFan67 | Implements tasks explicitly assigned to Claude #2, analyzes code, and reports changed files and test results. |

### Rules to prevent confusion and conflicting changes

1. **Always identify the assistant.** Start task reports and commit messages with `[ChatGPT]`, `[Claude-1]`, or `[Claude-2]`.
2. **One task, one owner.** Before editing, agree who owns the task and list the files that assistant may change.
3. **Do not edit the same file at the same time.** If another assistant is already changing a file, work on different files or wait for its Pull Request to be reviewed and merged.
4. **Use separate branches.** Suggested names: `ai/chatgpt/<task>`, `ai/claude-1/<task>`, and `ai/claude-2/<task>`. Never push experimental work directly to `main`.
5. **Do not overwrite other work.** Fetch the latest branch before starting. Do not replace a whole file with an older copy just to apply a small change; preserve unrelated changes.
6. **Every handoff must include:** purpose, files changed, important design decisions, commands/tests run, test results, known issues, and the branch or Pull Request URL.
7. **Review before integration.** ChatGPT helps coordinate integration and check for conflicts; the project owner makes the final decision before merging into `main`.
8. **Be honest about testing.** Never say a build or test passed unless it was actually run. Clearly mark untested code and platform-specific assumptions.
9. **Keep project facts current.** Read the existing source and build configuration before proposing architecture changes. Do not assume that old plans or documentation describe the current implementation.

### Task handoff template

```text
Assistant: [ChatGPT / Claude-1 / Claude-2]
Task:
Allowed files:
Do not modify:
Implementation notes:
Tests/commands run:
Results:
Known issues:
Branch / Pull Request:
Next handoff:
```

If two assistants propose conflicting implementations, stop and compare the actual source, requirements, and test results before choosing one. Do not combine incompatible changes automatically.

## Визуальное обновление моделей

Тренировочные дроны теперь имеют три различающихся силуэта и цветовые схемы. Blender-персонаж можно экспортировать в Panda3D BAM для нативного меню; runtime сохраняет процедурный fallback. Для преобразования GLB в BAM используется `panda3d-gltf`, установленный только в host/dev `requirements.txt`. Android-зависимости не расширяются этим Python-плагином.


### Импорт моделей из Blender Bridge

После экспорта моделей из Blender Bridge скопируйте их из папки `CSMobile Asset Pack/Exports` на компьютер с checkout репозитория. Затем из корня проекта выполните:

```bat
py -3.13 tools/import_blender_assets.py "C:\путь\к\CSMobile Asset Pack\Exports"
```

Скрипт проверяет GLB v2, копирует исходные модели в `models/characters`, `models/drones` и `models/arena`, а затем преобразует модели персонажа и дронов в Panda3D BAM через `gltf2bam`. Исходные GLB сохраняются рядом с BAM. Если конвертер не установлен, скрипт завершится с подсказкой; режим `--skip-bam` копирует только исходники, а игра продолжает использовать процедурные модели до появления BAM-файлов.

Персонаж меню и тренировочные дроны автоматически используют BAM-модели, если файлы присутствуют. При отсутствии или ошибке загрузки остаётся процедурный fallback. Импортёр работает только с локальными файлами и не открывает сетевые порты.
