# Svelte Integration with FastAPI

This document explains how the Svelte application is integrated with the FastAPI backend in the ValTarobot project.

## Overview

The ValTarobot project uses Svelte for the frontend and FastAPI for the backend. The Svelte application is built and served from the root of the FastAPI application.

## Directory Structure

- `mini-app/`: Contains the Telegram Mini App Svelte application
  - `dist/`: Contains the built Svelte application
    - `index.html`: The main HTML file for the Svelte application
    - `assets/`: Contains the static assets for the Svelte application
- `admin-panel/`: Contains the Admin Panel Svelte application (in development)
- `templates/`: Contains the HTML templates for the FastAPI application
  - `index.html`: The original HTML template for the admin panel (now replaced by Svelte)
  - `upload_images.html`: HTML template for the image upload page

## How It Works

1. The FastAPI application serves the Svelte application from the root route (`/`).
2. Static assets for the Svelte application are served from the `/assets` path.
3. If the Svelte application doesn't exist, a basic Svelte page is created on the fly.

## Implementation Details

The integration is implemented in the `fastapi_app.py` file:

```python
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница приложения - Svelte мини-приложение."""
    # Используем Svelte приложение вместо шаблона index.html
    svelte_index_path = os.path.join("mini-app", "dist", "index.html")

    if os.path.exists(svelte_index_path):
        # Если файл существует, читаем его содержимое и возвращаем
        with open(svelte_index_path, "r", encoding="utf-8") as f:
            content = f.read()
        return HTMLResponse(content=content)
    else:
        # Если файл не существует, логируем ошибку и создаем простую Svelte страницу
        logger.error("Svelte приложение не найдено. Создаем базовую Svelte страницу.")
        # Создаем директорию, если она не существует
        os.makedirs(os.path.dirname(svelte_index_path), exist_ok=True)
        
        # Создаем базовую Svelte страницу
        basic_svelte_content = """<!DOCTYPE html>
<html lang="ru">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Tarot Bot Svelte App</title>
    <link rel="stylesheet" href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css">
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
  </head>
  <body>
    <div id="app">
      <div class="container mt-5">
        <div class="row">
          <div class="col-12 text-center">
            <h1>Tarot Bot Svelte App</h1>
            <p>Базовая Svelte страница для Tarot Bot.</p>
            <div class="card mt-4">
              <div class="card-body">
                <h5 class="card-title">Карта дня</h5>
                <p class="card-text">Нажмите кнопку, чтобы получить карту дня.</p>
                <button class="btn btn-primary" id="daily-card-btn">Получить карту дня</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
    <script>
      document.addEventListener('DOMContentLoaded', function() {
        const dailyCardBtn = document.getElementById('daily-card-btn');
        if (dailyCardBtn) {
          dailyCardBtn.addEventListener('click', function() {
            alert('Функция получения карты дня будет реализована в полной версии приложения.');
          });
        }
      });
    </script>
  </body>
</html>"""
        
        # Записываем содержимое в файл
        with open(svelte_index_path, "w", encoding="utf-8") as f:
            f.write(basic_svelte_content)
            
        return HTMLResponse(content=basic_svelte_content)
```

Static assets are mounted in the FastAPI application:

```python
app.mount("/assets", StaticFiles(directory="mini-app/dist/assets"), name="svelte_assets")
```

## Testing

To test that the Svelte page is correctly served from the root, run the following script:

```bash
python test_svelte_page.py
```

This script will make a request to the root endpoint and verify that the Svelte page is correctly served.

## Building the Svelte Application

To build the Svelte application, use the provided build scripts:

### Unix/Linux/macOS

```bash
./build_svelte_apps.sh
```

### Windows

```cmd
build_svelte_apps.cmd
```

These scripts will build both the mini-app and admin-panel Svelte applications.

## Future Work

The admin panel is currently being migrated to Svelte. Once this migration is complete, the admin panel will be served from a separate route (e.g., `/admin`).