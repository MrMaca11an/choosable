# Choosable

**Мягкий визуальный помощник в повседневном выборе.** Первая вертикаль — ужин.

Один сервер, каталог и профиль пользователя для Web/PWA, компьютера, телефона, Telegram Mini App и бота.

## Интерфейс

![Desktop](docs/previews/desktop.webp)

[Мобильный выбор](docs/previews/mobile.webp) · [Результаты подбора](docs/previews/results.webp)

## Быстрый запуск

Python 3.12+

```bash
git clone https://github.com/MrMaca11an/choosable.git
cd choosable
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Откройте **http://127.0.0.1:8000**. Работает без ключа ИИ и без PostgreSQL (локальная SQLite). В Edge/Chrome можно установить PWA на рабочий стол. На Android/iOS после HTTPS-развёртывания — добавить приложение на главный экран.

## Что работает

- Диалог с фотографиями: настроение → способ получения еды → время/усилия → уточнение вкуса по информационной энтропии → бюджет → холодильник. Можно пропустить вопрос, вернуться, написать текстом или получить идеи раньше.
- Ранжирование на сервере: жёсткие ограничения, мягкие предпочтения, наличие ингредиентов; три варианта и понятные объяснения. Для доставки не выдаются придуманные цены, сроки и наличие.
- 32 оригинальных коротких рецепта на две порции и 59 ингредиентов, фотографии в формате WebP с Wikimedia Commons (лицензия, автор, ссылка, SHA-256, преобразования). Фото — пример подачи, состав может отличаться.
- Инкрементальное обучение на выборе и явной обратной связи; отдельный профиль, история, экспорт, удаление.
- Одноразовые коды подключения устройств (5 минут), Telegram Mini App проверяет initData с HMAC и сроком действия. Telegram-бот использует тот же каталог и память.
- Опциональный OpenRouter для понимания свободного текста. При недоступности модели включается локальный разбор. Ранжирование и проверка ограничений остаются детерминированными.

## Каналы и развёртывание

| Канал | Запуск |
|---|---|
| Web / PWA | `python app.py` локально либо Docker на сервере |
| Windows/macOS/Linux | `native/desktop`: Electron с безопасным изолированным WebView; по умолчанию локальный сервер |
| Android/iOS | `native/mobile`: Capacitor с общим UI, сборка на Android Studio/Xcode |
| Telegram Mini App | сервер с публичным HTTPS + Telegram-бот |
| Telegram bot | `python telegram_bot.py` с токеном, `/dinner`, `/profile`, `/exclude`, `/link` |

Для сервера:

```bash
cp .env.example .env
# Установите долгий случайный URL-safe POSTGRES_PASSWORD, PUBLIC_APP_URL (HTTPS).
docker compose up -d --build
# После получения токена через @BotFather:
docker compose --profile telegram up -d --build
```

Публичный HTTPS: проксируйте домен на 127.0.0.1:8000 (пример Caddyfile). В BotFather настройте Menu Button / Mini App с этим URL. Токен храните только на сервере. Если запускаете без Docker, переменные окружения нужно экспортировать самостоятельно или запускать из менеджера процессов; Python не читает .env автоматически.

OpenRouter: задайте `OPENROUTER_API_KEY` и `OPENROUTER_MODEL`. Внешней модели отправляется только текущая текстовая фраза и схема полей (не полная история/профиль).

### Desktop

```bash
cd native/desktop
npm install
# settings.json: доверенный публичный HTTPS URL; локальный дефолт http://127.0.0.1:8000
npm start
npm run dist
```

Сборка генерирует установщик для текущей ОС. Для Windows используйте Windows runner; для macOS — macOS. Подпись и публикация требуют аккаунтов владельца.

### Android / iOS

```bash
cd native/mobile
npm install
# Bash: export CHOOSABLE_URL=https://your-domain.example
# PowerShell: $env:CHOOSABLE_URL="https://your-domain.example"
npm run prepare:web
npx cap add android
npx cap sync android
npx cap open android
# iOS на macOS: npx cap add ios; npx cap sync ios; npx cap open ios
```

Собирайте APK/AAB в Android Studio, iOS в Xcode. Встроенная web-оболочка обращается к HTTPS API; CORS разрешает стандартные origin Capacitor. Режим без сети не выполняет серверное ранжирование. Для Android/iOS нет подписанных артефактов в репозитории.

См. [архитектуру и решения](docs/architecture.md), [лицензии фото](docs/media.md), [приёмочные сценарии](docs/acceptance.md).

## Приватность и ограничения

- Установите HTTPS, лимиты запросов, резервное копирование PostgreSQL и мониторинг перед публичным запуском. Бот и сервер не должны раскрывать секреты.
- Гостевой профиль привязан к секретному сеансу; вход на другом устройстве требует одноразового кода или проверенной Telegram-авторизации. Код заменяет локальный профиль, не объединяет данные. Для связки гостя с Telegram используйте /link КОД.
- Исключения проверяются по объявленным ингредиентам и известным группам, а не лабораторным данным: приложение не является сервисом медицинской проверки аллергенов. Проверяйте этикетки и перекрёстное загрязнение самостоятельно.
- Нет агрегатора ресторанов, корзины магазина, распознавания фото холодильника и подписанного релиза. Эти возможности требуют внешних интеграций/аккаунтов и отдельной проверки. Базовый подбор не зависит от них.
- Модель учится только на выбранных блюдах и явных откликах (а не на каждом просмотре или отказе), без скрытого вывода аллергий.

## Проверки

```bash
pip install httpx
python -m unittest discover -s tests -v
node --check web/app.js
```

Для импорта фото: `pip install Pillow`, `python scripts/import_media.py`, затем `python scripts/review_media.py`. Не запускайте seed повторно без необходимости: он перегенерирует каталог и удалит существующие метаданные изображений до повторного импорта.
