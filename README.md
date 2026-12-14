# CSMobile

**CSMobile** — независимый фанатский проект мобильного тактического экшена с оригинальными персонажами и интерфейсом, вдохновлёнными соревновательными играми.

Проект находится в разработке. Описание функций и разделов интерфейса не означает, что все игровые системы уже реализованы.

## Технологии

- **Python 3.13** — запуск приложения и логика.
- **Panda3D 1.11** — 3D-сцена и Android-сборка.
- **HTML5, CSS и JavaScript** — старый необязательный web-прототип; не используется нативным приложением.

## Структура

- `main.py` — точка входа нативного приложения Panda3D; открывает отдельное окно игры, не запуская браузер.
- `web/` — необязательный HTML-прототип, который не запускается через `main.py`.
- `engine/scene.py` — нативное меню приложения и переход в игру.
- `engine/gameplay.py` — первая игровая арена: персонаж, тренировочные дроны, энергетические импульсы, счёт, здоровье и сенсорное управление.
- `models/` — папка для моделей и лицензированных игровых ресурсов.
- `apks/` — папка назначения для локально собранного APK.
- `engine/dtge/` — DTGE (Dan1il Team Game Engine): базовый runtime, конфигурация приложения, delta-time и менеджер ресурсов.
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

DTGE 0.1.0 — собственный слой игрового runtime на Python поверх Panda3D. Сейчас он предоставляет:
- `DTGEApplication` — базовый класс приложения и общий цикл обновления.
- `DTGEConfig` — конфигурация окна и фона.
- `AssetManager` — безопасное разрешение путей к ресурсам внутри папки проекта.
- `delta_time` и `elapsed_time` — время кадра и накопленное время для обновления логики.

Это ранняя основа движка, а не отдельный графический движок с собственным рендерером: 3D-рендеринг пока выполняет Panda3D. API DTGE будет расширяться по мере разработки.

## Загрузочный экран

Нативное приложение Panda3D показывает краткий стартовый экран перед главным меню. Файлы в `web/` не запускаются автоматически.

## 3D-сцена Panda3D

```bat
py -3.13 main.py
```

Это запускает тот же нативный экран, который используется в приложении.

Нативная сцена включает меню и тренировочную арену. В арене есть передвижение, поворот, энергетические импульсы, летающие дроны-мишени, счёт и здоровье. На телефоне доступны экранные кнопки; на компьютере — WASD, Q/E и Space. Геометрия первого прототипа создаётся процедурно через Panda3D.

## Сборка APK на Windows

Android-сборка Panda3D официально поддерживается в Panda3D 1.11. Сборка создаёт Android App Bundle, после чего Bundletool преобразует его в универсальный APK.

Необходимы:

1. Python 3.13.
2. Panda3D 1.11-capable host build; Android wheel для ABI `arm64-v8a` загружается скриптом.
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
- `assets/characters/csmobile_hero.blend` — редактируемая сцена Blender;
- `assets/characters/csmobile_hero.glb` — экспорт модели, рига и анимации в glTF Binary.

Это генератор исходника модели: бинарные `.blend` и `.glb` появятся после запуска Blender и пока не лежат в репозитории. Перед подключением GLB к Android-сцене нужно проверить импортёр glTF и производительность на целевом устройстве.

## Contributors

- **Project creator** — project direction, design decisions, development and testing.
- [**RalseiFan67**](https://github.com/RalseiFan67) — team contributor; development.
- **ChatGPT (OpenAI)** — AI-assisted coding, debugging, architecture suggestions, and documentation.
- **Claude (Antropic) (Added by [**RalseiFan67**](https://github.com/RalseiFan67))** - AI-assisted coding.

## Team workflow

- Discuss larger changes before implementation.
- Develop substantial features in separate branches.
- Submit changes through Pull Requests for review.
- Keep `main` stable; merge changes after review and testing.
- Test the game after integrating changes, especially before preparing an Android build.
