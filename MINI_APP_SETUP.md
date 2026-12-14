# Настройка Telegram Mini App

## ✅ Статус: Mini-app собран и работает

### Доступ к приложению:
- **Локально:** http://localhost:5001/mini-app
- **Production:** https://your-domain.com/mini-app

## Как вызвать mini-app в Telegram?

### ✅ Способ 1: Через кнопку в боте (ДОБАВЛЕН)

Кнопка "🔮 Открыть приложение" автоматически появляется в команде `/start`.

**Что нужно сделать:**

1. **Добавить переменную окружения `MINI_APP_URL`** в `.env`:
```bash
# В /srv/ValTarobot/.env
MINI_APP_URL=https://your-domain.com/mini-app
```

2. **Настроить домен** (выберите один вариант):

#### Вариант A: Один домен (текущий)
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:5001;
        # ... остальные настройки
    }
}
```
**URL:** `https://your-domain.com/mini-app`

#### Вариант B: Поддомен (рекомендуется)
```nginx
server {
    listen 80;
    server_name app.your-domain.com;

    location / {
        proxy_pass http://localhost:5001/mini-app;
        # ... остальные настройки
    }
}
```
**URL:** `https://app.your-domain.com`

3. **Перезапустить бота:**
```bash
sudo systemctl restart valtarobot.service
```

### Способ 2: Через команду бота

Добавьте команду `/app` для прямого открытия:

```python
@router.message(Command("app"))
async def open_mini_app(message: Message):
    """Открыть mini-app напрямую."""
    import os
    mini_app_url = os.environ.get("MINI_APP_URL", "https://your-domain.com/mini-app")

    keyboard = [[
        InlineKeyboardButton(
            text="🔮 Открыть приложение",
            web_app=WebAppInfo(url=mini_app_url)
        )
    ]]
    reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

    await message.reply(
        "Нажмите кнопку ниже, чтобы открыть приложение:",
        reply_markup=reply_markup
    )
```

### Способ 3: Menu Button (в BotFather)

1. Откройте [@BotFather](https://t.me/botfather)
2. Отправьте `/setmenubutton`
3. Выберите вашего бота
4. Введите название: "Открыть приложение"
5. Введите URL: `https://your-domain.com/mini-app`

## Нужен ли отдельный домен?

**НЕТ, не обязательно.** Есть три варианта:

### 1. Один домен (проще)
```
https://your-domain.com/         → админка
https://your-domain.com/mini-app → mini-app
https://your-domain.com/api      → API
```
**Плюсы:** Один SSL, меньше настроек
**Минусы:** Все в одном месте

### 2. Поддомены (рекомендуется)
```
https://admin.your-domain.com → админка
https://app.your-domain.com   → mini-app
https://api.your-domain.com   → API
```
**Плюсы:** Изоляция, лучшее кэширование
**Минусы:** Больше настроек nginx

### 3. Отдельный домен (для больших проектов)
```
https://valtarobot.com     → бот сайт
https://app.tarobot.com    → mini-app
https://api.tarobot.com    → API
```

## Текущие файлы:

```
/srv/ValTarobot/
├── mini-app/
│   ├── src/              # Исходный код Svelte
│   ├── package.json
│   └── vite.config.js    # Сборка в static/mini-app
├── static/mini-app/      # Собранное приложение
│   ├── index.html        ✅
│   └── assets/
│       ├── index-*.js    ✅
│       └── index-*.css   ✅
└── fastapi_app.py        # Сервер (порт 5001)
```

## Как обновить mini-app:

```bash
cd /srv/ValTarobot/mini-app
npm run build
# Файлы автоматически попадут в static/mini-app/
sudo chown -R valtarobot:valtarobot ../static/mini-app/
```

## Проверка работоспособности:

```bash
# 1. Проверить локально
curl http://localhost:5001/mini-app

# 2. Проверить assets
curl http://localhost:5001/static/mini-app/assets/index-*.css
curl http://localhost:5001/static/mini-app/assets/index-*.js

# 3. Проверить в браузере
# Откройте: http://localhost:5001/mini-app
```

## Что дальше?

1. **Настройте домен** и добавьте `MINI_APP_URL` в `.env`
2. **Настройте SSL** для HTTPS (обязательно для Telegram Web App)
3. **Перезапустите бота:** `sudo systemctl restart valtarobot.service`
4. **Проверьте в Telegram:** `/start` → кнопка "🔮 Открыть приложение"

## Требования Telegram Web App:

- ✅ HTTPS обязателен (работает через ngrok для тестов)
- ✅ Telegram Web App JS SDK подключен
- ✅ Responsive дизайн (Bootstrap)
- ✅ API endpoints готовы

## Полезные ссылки:

- [Telegram Web Apps Docs](https://core.telegram.org/bots/webapps)
- [aiogram WebApp](https://docs.aiogram.dev/en/latest/telegram/types/web_app_info.html)
- [Svelte Docs](https://svelte.dev/)
