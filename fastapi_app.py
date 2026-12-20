"""
FastAPI реализация административного интерфейса
"""
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from io import BytesIO

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.security import APIKeyHeader, HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from config import S3_BUCKET_NAME, USE_S3_FOR_IMAGES

# Используем DynamoDB модули
from db import DynamoDBManager
from dynamo_bot_texts import create_text, get_all_texts, update_text
from dynamo_buttons import create_button, get_all_buttons, update_button
from dynamo_models import BotTextModel, ButtonModel, CardModel, OpenAIPromptModel, ReadingModel, UserModel
from dynamo_tarot_data import get_daily_card, get_random_card
from logging_config import logger
from logging_utils import log_tg
from s3_utils import check_s3_connection, ensure_bucket_exists, list_images, upload_fileobj
from scripts.analytics_api import router as analytics_router

# Импортируем роутеры для расширенных API
# from scripts.stripe_payment_api import router as stripe_router
# Импортируем API для мини-приложения
from tarot_mini_app_api import handle_mini_app_error, mini_app_api


# Создаем функцию контекстного менеджера для lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Код, выполняемый при запуске приложения
    DynamoDBManager.ensure_initialized()
    logger.info("База данных инициализирована")
    yield
    # Код, выполняемый при завершении приложения
    logger.info("Приложение завершает работу")


# Создаем приложение FastAPI
app = FastAPI(
    title="Tarot Bot API",
    description="API для управления всеми аспектами Tarot Bot",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)
# Настраиваем шаблоны Jinja2
templates = Jinja2Templates(directory="templates")
# Настраиваем статические файлы
app.mount("/static", StaticFiles(directory="static"), name="static")

# Монтируем статические файлы из Svelte приложения
# Svelte приложение собрано в директорию static/mini-app
# Проверяем существование директории с ассетами перед монтированием
mini_app_assets_dir = os.path.join("static", "mini-app", "assets")
if os.path.exists(mini_app_assets_dir) and os.path.isdir(mini_app_assets_dir):
    logger.info(f"Mini-app assets найдены в {mini_app_assets_dir}")
else:
    logger.warning("Mini-app assets не найдены. Запустите: cd mini-app && npm run build")

# Настраиваем CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене лучше указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Настраиваем базовую аутентификацию
security = HTTPBasic()
api_key_header = APIKeyHeader(name="X-API-Key")

# Секрет из окружения или по умолчанию для разработки
SECRET_API_KEY = os.environ.get("API_KEY", "dev_api_key")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin")


# Функция проверки API ключа
def verify_api_key(api_key: str = Depends(api_key_header)):
    if api_key != SECRET_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный API ключ",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return True


# Функция для проверки базовой аутентификации
def verify_admin(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = credentials.username == ADMIN_USERNAME
    correct_password = credentials.password == ADMIN_PASSWORD
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные учетные данные",
            headers={"WWW-Authenticate": "Basic"},
        )
    return True


# Модели данных для API
class BotTextUpdate(BaseModel):
    text: str


class BotTextCreate(BaseModel):
    key: str
    text: str
    description: str | None = None


class OpenAIPromptCreate(BaseModel):
    prompt_id: str
    system_prompt: str | None = None
    user_prompt_template: str
    description: str | None = None
    max_tokens: int = 500
    temperature: float = 0.7


class OpenAIPromptUpdate(BaseModel):
    system_prompt: str | None = None
    user_prompt_template: str | None = None
    description: str | None = None
    max_tokens: int | None = None
    temperature: float | None = None


class CardCreate(BaseModel):
    key: str
    name: str
    description: str
    upright_meaning: str
    reversed_meaning: str
    image_url: str | None = None


class ReadingRequest(BaseModel):
    telegram_id: int
    question: str | None = None
    layout_type: str = "single"


class StatisticsFilter(BaseModel):
    start_date: datetime | None = None
    end_date: datetime | None = None
    telegram_id: int | None = None


class ButtonUpdate(BaseModel):
    text: str
    url: str | None = None
    category: str | None = None
    description: str | None = None
    is_visible: bool | None = None


class ButtonCreate(BaseModel):
    button_id: str
    text: str
    url: str | None = None
    category: str = "default"
    description: str | None = None
    is_visible: bool = True


# Основные маршруты
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница приложения - Административный интерфейс."""
    # Используем шаблон index.html для административного интерфейса
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/mini-app", response_class=HTMLResponse)
async def mini_app(request: Request):
    """Страница мини-приложения Svelte."""
    # Используем Svelte приложение
    svelte_index_path = os.path.join("static", "mini-app", "index.html")

    if os.path.exists(svelte_index_path):
        # Если файл существует, читаем его содержимое и возвращаем
        with open(svelte_index_path, encoding="utf-8") as f:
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


@app.get("/upload-images", response_class=HTMLResponse)
async def upload_images_page(request: Request):
    """Страница для загрузки изображений."""
    return templates.TemplateResponse("upload_images.html", {"request": request})


# API эндпоинты для управления текстами бота
@app.get("/api/bot-texts", tags=["Bot Texts"])
async def get_bot_texts():
    """Получение всех текстов бота."""
    # Получаем все тексты из DynamoDB
    texts_dict = get_all_texts()

    # Преобразуем в список для API
    result = []
    for key, text in texts_dict.items():
        # Получаем полную модель для описания
        try:
            bot_text = BotTextModel.get(key)
            description = bot_text.description if hasattr(bot_text, 'description') else None
            result.append({
                "key": key,
                "text": text,
                "description": description
            })
        except BotTextModel.DoesNotExist:
            # Если запись не существует, добавляем только ключ и текст
            result.append({
                "key": key,
                "text": text,
                "description": None
            })

    return result


@app.get("/api/bot-text/key/{key}", tags=["Bot Texts"])
async def get_bot_text_by_key(key: str):
    """ Получение текста бота по ключу """
    try:
        bot_text = BotTextModel.get(key)
        return {
            "key": bot_text.key,
            "text": bot_text.text,
            "description": bot_text.description if hasattr(bot_text, 'description') else None
        }
    except BotTextModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Текст с ключом '{key}' не найден") from None

@app.post("/api/bot-text", tags=["Bot Texts"], dependencies=[Depends(verify_api_key)])
async def create_bot_text(text_data: BotTextCreate):
    """Создание нового текста бота."""
    try:
        # Проверяем, существует ли уже текст с таким ключом
        try:
            existing_text = BotTextModel.get(text_data.key)
            if existing_text:
                raise HTTPException(
                    status_code=409,
                    detail=f"Текст с ключом '{text_data.key}' уже существует"
                )
        except BotTextModel.DoesNotExist:
            pass

        # Создаем новый текст
        success = create_text(
            key=text_data.key,
            text=text_data.text,
            description=text_data.description
        )

        if not success:
            raise HTTPException(status_code=500, detail="Ошибка при создании текста")

        return {"success": True, "message": f"Текст '{text_data.key}' успешно создан"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании текста: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании текста: {str(e)}") from e

@app.put("/api/bot-text/key/{key}", tags=["Bot Texts"], dependencies=[Depends(verify_api_key)])
async def update_bot_text_by_key(key: str, text_update: BotTextUpdate):
    """Обновление текста бота по ключу."""
    success = update_text(key, text_update.text)

    if success:
        return {"success": True, "message": f"Текст для ключа '{key}' успешно обновлен"}
    else:
        raise HTTPException(
            status_code=404,
            detail=f"Текст с ключом '{key}' не найден или произошла ошибка при обновлении"
        )


@app.delete("/api/bot-text/key/{key}", tags=["Bot Texts"], dependencies=[Depends(verify_api_key)])
async def delete_bot_text(key: str):
    """Удаление текста бота по ключу."""
    try:
        # Проверяем существование текста
        try:
            text = BotTextModel.get(key)
        except BotTextModel.DoesNotExist:
            raise HTTPException(status_code=404, detail=f"Текст с ключом '{key}' не найден") from None
        # Удаляем текст
        text.delete()
        return {"success": True, "message": f"Текст '{key}' успешно удален"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при удалении текста '{key}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении текста: {str(e)}") from e

# API эндпоинты для управления промптами OpenAI
@app.get("/api/openai-prompts", tags=["OpenAI Prompts"])
async def get_openai_prompts():
    """Получение всех промптов OpenAI."""
    try:
        # Получаем все промпты из DynamoDB
        prompts = OpenAIPromptModel.get_all_prompts()
        return prompts
    except Exception as e:
        logger.error(f"Ошибка при получении промптов OpenAI: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении промптов: {str(e)}") from e

@app.get("/api/openai-prompt/{prompt_id}", tags=["OpenAI Prompts"])
async def get_openai_prompt(prompt_id: str):
    """Получение промпта OpenAI по ID."""
    try:
        prompt = OpenAIPromptModel.get_prompt(prompt_id)
        if prompt is None:
            raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден")
        return prompt
    except OpenAIPromptModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден") from None
    except Exception as e:
        logger.error(f"Ошибка при получении промпта '{prompt_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении промпта: {str(e)}") from e

@app.post("/api/openai-prompt", tags=["OpenAI Prompts"], dependencies=[Depends(verify_api_key)])
async def create_openai_prompt(prompt_data: OpenAIPromptCreate):
    """Создание нового промпта OpenAI."""
    try:
        # Проверяем, существует ли промпт с таким ID
        existing_prompt = OpenAIPromptModel.get_prompt(prompt_data.prompt_id)
        if existing_prompt is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Промпт с ID '{prompt_data.prompt_id}' уже существует"
            )

        # Создаем новый промпт
        new_prompt = OpenAIPromptModel.create_prompt(
            prompt_id=prompt_data.prompt_id,
            system_prompt=prompt_data.system_prompt,
            user_prompt_template=prompt_data.user_prompt_template,
            description=prompt_data.description,
            max_tokens=prompt_data.max_tokens,
            temperature=prompt_data.temperature
        )

        if new_prompt is None:
            raise HTTPException(status_code=500, detail="Ошибка при создании промпта")

        return {"success": True, "message": f"Промпт '{prompt_data.prompt_id}' успешно создан"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании промпта: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании промпта: {str(e)}") from e

@app.put("/api/openai-prompt/{prompt_id}", tags=["OpenAI Prompts"], dependencies=[Depends(verify_api_key)])
async def update_openai_prompt(prompt_id: str, prompt_data: OpenAIPromptUpdate):
    """Обновление промпта OpenAI."""
    try:
        # Проверяем существование промпта
        existing_prompt = OpenAIPromptModel.get_prompt(prompt_id)
        if existing_prompt is None:
            raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден")

        # Собираем словарь обновлений (только непустые поля)
        updates = {}
        if prompt_data.system_prompt is not None:
            updates["system_prompt"] = prompt_data.system_prompt
        if prompt_data.user_prompt_template is not None:
            updates["user_prompt_template"] = prompt_data.user_prompt_template
        if prompt_data.description is not None:
            updates["description"] = prompt_data.description
        if prompt_data.max_tokens is not None:
            updates["max_tokens"] = prompt_data.max_tokens
        if prompt_data.temperature is not None:
            updates["temperature"] = prompt_data.temperature

        # Выполняем обновление
        success = OpenAIPromptModel.update_prompt(prompt_id, **updates)

        if success:
            return {"success": True, "message": f"Промпт '{prompt_id}' успешно обновлен"}
        else:
            raise HTTPException(status_code=500, detail="Ошибка при обновлении промпта")
    except OpenAIPromptModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден") from None
    except Exception as e:
        logger.error(f"Ошибка при обновлении промпта '{prompt_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении промпта: {str(e)}") from e

@app.delete("/api/openai-prompt/{prompt_id}", tags=["OpenAI Prompts"], dependencies=[Depends(verify_api_key)])
async def delete_openai_prompt(prompt_id: str):
    """Удаление промпта OpenAI."""
    try:
        # Проверяем существование промпта
        existing_prompt = OpenAIPromptModel.get_prompt(prompt_id)
        if existing_prompt is None:
            raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден")

        # Получаем и удаляем объект промпта
        prompt = OpenAIPromptModel.get(prompt_id)
        prompt.delete()

        return {"success": True, "message": f"Промпт '{prompt_id}' успешно удален"}
    except OpenAIPromptModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден") from None
    except Exception as e:
        logger.error(f"Ошибка при удалении промпта '{prompt_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении промпта: {str(e)}") from e

# API эндпоинты для загрузки и управления изображениями
@app.post("/api/upload-image", tags=["Images"], dependencies=[Depends(verify_api_key)])
async def upload_image(file: UploadFile = File(...), folder: str | None = Form("images")):
    """
    Загрузка изображения в S3.

    Args:
        file: Файл изображения
        folder: Папка для сохранения (опционально, по умолчанию "images")

    Returns:
        dict: URL загруженного изображения
    """
    # Проверяем, включено ли использование S3
    if not USE_S3_FOR_IMAGES:
        raise HTTPException(
            status_code=400,
            detail="Загрузка изображений в S3 отключена. Установите USE_S3_FOR_IMAGES=True в конфигурации."
        )

    # Проверяем подключение к S3
    if not check_s3_connection():
        raise HTTPException(
            status_code=500,
            detail="Не удалось подключиться к S3. Проверьте учетные данные AWS и конфигурацию."
        )

    # Убеждаемся, что бакет существует
    if not ensure_bucket_exists():
        raise HTTPException(
            status_code=500,
            detail=f"Не удалось обеспечить существование бакета S3 {S3_BUCKET_NAME}."
        )

    try:
        # Проверяем, что файл является изображением
        content_type = file.content_type
        if not content_type or not content_type.startswith('image/'):
            raise HTTPException(
                status_code=400,
                detail=f"Файл должен быть изображением, получен {content_type}"
            )

        # Получаем расширение файла
        filename = file.filename

        # Создаем уникальное имя файла
        import uuid
        safe_filename = filename.replace(' ', '_').lower()
        object_name = f"{folder}/{uuid.uuid4()}-{safe_filename}"

        # Читаем содержимое файла
        contents = await file.read()
        file_obj = BytesIO(contents)

        # Загружаем файл в S3
        s3_url = upload_fileobj(file_obj, object_name)

        if not s3_url:
            raise HTTPException(
                status_code=500,
                detail="Не удалось загрузить изображение в S3"
            )

        return {"success": True, "image_url": s3_url, "filename": filename}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при загрузке изображения: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при загрузке изображения: {str(e)}"
        ) from e


@app.get("/api/images", tags=["Images"], dependencies=[Depends(verify_api_key)])
async def get_images(prefix: str = Query("images/", description="Префикс для фильтрации изображений")):
    """
    Получение списка изображений из S3.

    Args:
        prefix: Префикс для фильтрации изображений (по умолчанию "images/")

    Returns:
        List[Dict]: Список изображений с их URL и метаданными
    """
    # Проверяем, включено ли использование S3
    if not USE_S3_FOR_IMAGES:
        raise HTTPException(
            status_code=400,
            detail="Использование S3 для изображений отключено. Установите USE_S3_FOR_IMAGES=True в конфигурации."
        )

    # Проверяем подключение к S3
    if not check_s3_connection():
        raise HTTPException(
            status_code=500,
            detail="Не удалось подключиться к S3. Проверьте учетные данные AWS и конфигурацию."
        )

    try:
        # Получаем список изображений из S3
        images = list_images(prefix)
        return images
    except Exception as e:
        logger.error(f"Ошибка при получении списка изображений: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при получении списка изображений: {str(e)}"
        ) from e


# API эндпоинты для работы с картами Таро
@app.post("/api/upload-card-image", tags=["Tarot Cards"], dependencies=[Depends(verify_api_key)])
async def upload_card_image(file: UploadFile = File(...), card_key: str | None = Form(None)):
    """
    Загрузка изображения карты в S3.

    Args:
        file: Файл изображения
        card_key: Ключ карты (опционально)

    Returns:
        dict: URL загруженного изображения
    """
    # Проверяем, включено ли использование S3
    if not USE_S3_FOR_IMAGES:
        raise HTTPException(
            status_code=400,
            detail="Загрузка изображений в S3 отключена. Установите USE_S3_FOR_IMAGES=True в конфигурации."
        )

    # Проверяем подключение к S3
    if not check_s3_connection():
        raise HTTPException(
            status_code=500,
            detail="Не удалось подключиться к S3. Проверьте учетные данные AWS и конфигурацию."
        )

    # Убеждаемся, что бакет существует
    if not ensure_bucket_exists():
        raise HTTPException(
            status_code=500,
            detail=f"Не удалось обеспечить существование бакета S3 {S3_BUCKET_NAME}."
        )

    try:
        # Проверяем, что файл является изображением
        content_type = file.content_type
        if not content_type or not content_type.startswith('image/'):
            raise HTTPException(
                status_code=400,
                detail=f"Файл должен быть изображением, получен {content_type}"
            )

        # Получаем расширение файла
        filename = file.filename
        extension = filename.split('.')[-1] if '.' in filename else 'jpg'

        # Создаем уникальное имя файла
        import uuid
        object_name = f"images/card_{card_key or uuid.uuid4()}.{extension}"

        # Читаем содержимое файла
        contents = await file.read()
        file_obj = BytesIO(contents)

        # Загружаем файл в S3
        s3_url = upload_fileobj(file_obj, object_name)

        if not s3_url:
            raise HTTPException(
                status_code=500,
                detail="Не удалось загрузить изображение в S3"
            )

        # Если указан ключ карты, обновляем URL изображения в базе данных
        if card_key:
            try:
                card = CardModel.get(card_key)
                card.image_url = s3_url
                card.save()
                logger.info(f"Обновлен URL изображения для карты {card_key}: {s3_url}")
            except CardModel.DoesNotExist:
                logger.warning(f"Карта с ключом {card_key} не найдена при обновлении URL изображения")
            except Exception as e:
                logger.error(f"Ошибка при обновлении URL изображения для карты {card_key}: {e}")

        return {"success": True, "image_url": s3_url, "card_key": card_key}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при загрузке изображения: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при загрузке изображения: {str(e)}"
        ) from e


@app.get("/api/cards", tags=["Tarot Cards"])
async def get_all_cards():  # Получение всех карт Таро
    log_tg("Получение всех карт Таро")
    try:
        cards = []
        for card in CardModel.scan():
            cards.append({
                "key": card.key,
                "name": card.name,
                "description": card.description,
                "upright_meaning": card.upright_meaning,
                "reversed_meaning": card.reversed_meaning,
                "image_url": card.image_url
            })
        return cards
    except Exception as e:
        logger.error(f"Ошибка при получении карт: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении карт: {str(e)}") from e

@app.get("/api/card/{card_key}", tags=["Tarot Cards"])
async def get_card(card_key: str):
    """Получение карты Таро по ключу."""
    try:
        card = CardModel.get(card_key)
        return {
            "key": card.key,
            "name": card.name,
            "description": card.description,
            "upright_meaning": card.upright_meaning,
            "reversed_meaning": card.reversed_meaning,
            "image_url": card.image_url
        }
    except CardModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Карта с ключом {card_key} не найдена") from None
    except Exception as e:
        logger.error(f"Ошибка при получении карты {card_key}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении карты: {str(e)}") from e

@app.get("/api/card/random", tags=["Tarot Cards"])
async def get_random_tarot_card():
    """Получение случайной карты Таро."""
    card, is_reversed = get_random_card()
    return {"card": card, "is_reversed": is_reversed}


@app.post("/api/card", tags=["Tarot Cards"], dependencies=[Depends(verify_api_key)])
async def create_card(card_data: CardCreate):
    """Создание новой карты Таро."""
    try:
        # Проверяем, существует ли карта с таким ключом
        try:
            existing_card = CardModel.get(card_data.key)
            if existing_card:
                raise HTTPException(
                    status_code=409,
                    detail=f"Карта с ключом {card_data.key} уже существует"
                )
        except CardModel.DoesNotExist:
            pass

        # Создаем новую карту
        card = CardModel(
            key=card_data.key,
            name=card_data.name,
            description=card_data.description,
            upright_meaning=card_data.upright_meaning,
            reversed_meaning=card_data.reversed_meaning,
            image_url=card_data.image_url
        )
        card.save()

        return {
            "success": True,
            "message": f"Карта '{card_data.name}' успешно создана",
            "card_key": card_data.key
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании карты: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании карты: {str(e)}") from e

@app.put("/api/card/{card_key}", tags=["Tarot Cards"], dependencies=[Depends(verify_api_key)])
async def update_card(card_key: str, card_data: CardCreate):
    """Обновление карты Таро."""
    try:
        # Проверяем существование карты
        try:
            card = CardModel.get(card_key)
        except CardModel.DoesNotExist:
            raise HTTPException(status_code=404, detail=f"Карта с ключом {card_key} не найдена") from None
        # Обновляем поля карты
        card.name = card_data.name
        card.description = card_data.description
        card.upright_meaning = card_data.upright_meaning
        card.reversed_meaning = card_data.reversed_meaning
        card.image_url = card_data.image_url
        card.save()

        return {"success": True, "message": f"Карта с ключом {card_key} успешно обновлена"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при обновлении карты {card_key}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении карты: {str(e)}") from e
# API эндпоинты для работы с пользователями
@app.get("/api/users", tags=["Users"], dependencies=[Depends(verify_admin)])
async def get_users(limit: int = Query(100, description="Максимальное количество пользователей")):
    """Получение списка пользователей."""
    try:
        users = []
        for user in UserModel.scan(limit=limit):
            users.append({
                "telegram_id": user.telegram_id,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "last_reading_date": user.last_reading_date.isoformat() if user.last_reading_date else None
            })
        return users
    except Exception as e:
        logger.error(f"Ошибка при получении пользователей: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении пользователей: {str(e)}") from e

@app.get("/api/user/{telegram_id}", tags=["Users"], dependencies=[Depends(verify_api_key)])
async def get_user(telegram_id: int):
    """Получение пользователя по Telegram ID."""
    try:
        user = UserModel.get(telegram_id)
        return {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "last_reading_date": user.last_reading_date.isoformat() if user.last_reading_date else None,
            "can_read_daily": user.can_read_daily
        }
    except UserModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Пользователь с Telegram ID {telegram_id} не найден") from None
    except Exception as e:
        logger.error(f"Ошибка при получении пользователя {telegram_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении пользователя: {str(e)}") from e

# API эндпоинты для работы с чтениями
@app.get("/api/readings", tags=["Readings"], dependencies=[Depends(verify_admin)])
async def get_readings(limit: int = Query(100, description="Максимальное количество чтений")):
    """Получение всех чтений."""
    try:
        readings = []
        for reading in ReadingModel.scan(limit=limit):
            readings.append({
                "id": reading.id,
                "telegram_id": reading.telegram_id,
                "layout_type": reading.layout_type,
                "timestamp": reading.timestamp.isoformat() if reading.timestamp else None,
                "question": reading.question,
                "cards": [
                    {
                        "card_id": card_map.card_id,
                        "name": card_map.name,
                        "position": card_map.position,
                        "is_reversed": card_map.is_reversed
                    } for card_map in reading.cards
                ],
                "interpretation": reading.interpretation
            })
        return readings
    except Exception as e:
        logger.error(f"Ошибка при получении чтений: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении чтений: {str(e)}") from e

@app.get("/api/reading/{reading_id}", tags=["Readings"], dependencies=[Depends(verify_api_key)])
async def get_reading(reading_id: str):
    """Получение чтения по ID."""
    try:
        reading = ReadingModel.get(reading_id)
        return {
            "id": reading.id,
            "telegram_id": reading.telegram_id,
            "layout_type": reading.layout_type,
            "timestamp": reading.timestamp.isoformat() if reading.timestamp else None,
            "question": reading.question,
            "cards": [
                {
                    "card_id": card_map.card_id,
                    "name": card_map.name,
                    "position": card_map.position,
                    "is_reversed": card_map.is_reversed
                } for card_map in reading.cards
            ],
            "interpretation": reading.interpretation
        }
    except ReadingModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Чтение с ID {reading_id} не найдено") from None
    except Exception as e:
        logger.error(f"Ошибка при получении чтения {reading_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении чтения: {str(e)}") from e

@app.get("/api/user/{telegram_id}/readings", tags=["Readings"], dependencies=[Depends(verify_api_key)])
async def get_user_readings(
        telegram_id: int,
        limit: int = Query(10, description="Максимальное количество чтений")
):
    """Получение чтений пользователя."""
    try:
        readings = []
        user_readings = ReadingModel.scan(
            filter_condition=(ReadingModel.telegram_id == telegram_id),
            limit=limit
        )

        for reading in user_readings:
            readings.append({
                "id": reading.id,
                "layout_type": reading.layout_type,
                "timestamp": reading.timestamp.isoformat() if reading.timestamp else None,
                "question": reading.question,
                "cards": [
                    {
                        "card_id": card_map.card_id,
                        "name": card_map.name,
                        "position": card_map.position,
                        "is_reversed": card_map.is_reversed
                    } for card_map in reading.cards
                ],
                "interpretation": reading.interpretation
            })

        # Сортируем по времени, сначала новые
        readings.sort(key=lambda x: x["timestamp"] if x["timestamp"] else "", reverse=True)
        return readings
    except Exception as e:
        logger.error(f"Ошибка при получении чтений пользователя {telegram_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при получении чтений пользователя: {str(e)}"
        ) from e


@app.post("/api/reading", tags=["Readings"], dependencies=[Depends(verify_api_key)])
async def create_reading(request: ReadingRequest):
    """Создание нового чтения."""
    try:
        # Получаем пользователя
        try:
            user = UserModel.get(request.telegram_id)
        except UserModel.DoesNotExist:
            # Создаем пользователя, если он не существует
            user = UserModel(telegram_id=request.telegram_id)
            user.save()

        # Получаем случайную карту
        card, is_reversed = get_random_card()

        # Создаем запись о чтении
        cards_data = [{
            'card_id': card['key'],  # Используем ключ вместо id
            'name': card['name'],
            'position': 'single',
            'is_reversed': is_reversed
        }]

        meaning = card['reversed_meaning'] if is_reversed else card['upright_meaning']
        interpretation = f"Карта: {card['name']}\n\n{meaning}"

        reading = ReadingModel.create_reading(
            telegram_id=request.telegram_id,
            layout_type=request.layout_type,
            cards=cards_data,
            question=request.question,
            interpretation=interpretation
        )

        if reading is None:
            raise HTTPException(status_code=500, detail="Ошибка при создании чтения")

        return {
            "success": True,
            "reading_id": reading.id,
            "card": card,
            "is_reversed": is_reversed,
            "interpretation": interpretation
        }
    except Exception as e:
        logger.error(f"Ошибка при создании чтения: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании чтения: {str(e)}") from e

@app.post("/api/user/{telegram_id}/daily-card", tags=["Readings"], dependencies=[Depends(verify_api_key)])
async def request_daily_card(telegram_id: int):
    """Запрос ежедневной карты для пользователя."""
    daily_card = get_daily_card(telegram_id)

    if daily_card is None:
        raise HTTPException(
            status_code=403,
            detail="Пользователь уже получал карту сегодня или произошла ошибка"
        )

    return daily_card


# API эндпоинты для статистики
@app.get("/api/statistics", tags=["Statistics"], dependencies=[Depends(verify_admin)])
async def get_statistics():
    """Получение общей статистики."""
    try:
        # Количество пользователей
        users_count = UserModel.count()

        # Количество чтений
        readings_count = 0
        for _ in ReadingModel.scan():
            readings_count += 1

        # Количество текстов
        texts_count = 0
        for _ in BotTextModel.scan():
            texts_count += 1

        # Количество промптов
        prompts_count = 0
        for _ in OpenAIPromptModel.scan():
            prompts_count += 1

        # Количество карт
        cards_count = 0
        for _ in CardModel.scan():
            cards_count += 1

        # Статистика по типам раскладов
        layout_stats = {}
        for reading in ReadingModel.scan():
            layout_type = reading.layout_type
            layout_stats[layout_type] = layout_stats.get(layout_type, 0) + 1

        # Последние 30 дней
        today = datetime.now()
        thirty_days_ago = today - timedelta(days=30)

        # Чтения за последние 30 дней
        recent_readings = 0
        for reading in ReadingModel.scan():
            if reading.timestamp and reading.timestamp >= thirty_days_ago:
                recent_readings += 1

        # Новые пользователи за последние 30 дней
        new_users = 0
        for user in UserModel.scan():
            if user.created_at and user.created_at >= thirty_days_ago:
                new_users += 1

        return {
            "total_users": users_count,
            "total_readings": readings_count,
            "total_texts": texts_count,
            "total_prompts": prompts_count,
            "total_cards": cards_count,
            "layout_statistics": layout_stats,
            "recent_readings": recent_readings,
            "new_users_last_30_days": new_users,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении статистики: {str(e)}") from e

# Эндпоинт здоровья для проверки работоспособности API
@app.get("/health", tags=["System"])
async def health_check():
    """Проверка работоспособности API."""
    try:
        # Проверяем подключение к DynamoDB
        tables_ok = False
        try:
            # Проверяем доступность хотя бы одной таблицы
            for _ in BotTextModel.scan(limit=1):
                tables_ok = True
                break
        except Exception:
            tables_ok = False

        return {
            "status": "ok" if tables_ok else "degraded",
            "timestamp": datetime.now().isoformat(),
            "database": "connected" if tables_ok else "disconnected",
            "message": "API работает нормально" if tables_ok else "Проблемы с базой данных"
        }
    except Exception as e:
        logger.error(f"Ошибка при проверке работоспособности: {e}")
        return {
            "status": "error",
            "timestamp": datetime.now().isoformat(),
            "message": f"Ошибка: {str(e)}"
        }


# API эндпоинты для работы с кнопками бота
@app.get("/api/buttons", tags=["Buttons"])
async def get_buttons():
    """Получение всех кнопок бота."""
    try:
        buttons = get_all_buttons()
        return buttons
    except Exception as e:
        logger.error(f"Ошибка при получении кнопок: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении кнопок: {str(e)}") from e

@app.get("/api/buttons/category/{category}", tags=["Buttons"])
async def get_buttons_by_category(category: str):
    """Получение кнопок бота по категории."""
    try:
        buttons = ButtonModel.get_buttons_by_category(category)
        return [
            {
                "button_id": button.button_id,
                "text": button.text,
                "url": button.url,
                "category": button.category,
                "description": button.description if hasattr(button, 'description') else None,
                "is_visible": button.is_visible
            }
            for button in buttons
        ]
    except Exception as e:
        logger.error(f"Ошибка при получении кнопок категории '{category}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении кнопок: {str(e)}") from e

@app.get("/api/button/{button_id}", tags=["Buttons"])
async def get_button(button_id: str):
    """Получение кнопки бота по ID."""
    try:
        button = ButtonModel.get(button_id)
        return {
            "button_id": button.button_id,
            "text": button.text,
            "url": button.url,
            "category": button.category,
            "description": button.description if hasattr(button, 'description') else None,
            "is_visible": button.is_visible
        }
    except ButtonModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Кнопка с ID '{button_id}' не найдена") from None
    except Exception as e:
        logger.error(f"Ошибка при получении кнопки '{button_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении кнопки: {str(e)}") from e

@app.post("/api/button", tags=["Buttons"], dependencies=[Depends(verify_api_key)])
async def create_button_api(button_data: ButtonCreate):
    """Создание новой кнопки бота."""
    try:
        # Проверяем, существует ли кнопка с таким ID
        try:
            existing_button = ButtonModel.get(button_data.button_id)
            if existing_button:
                raise HTTPException(
                    status_code=409,
                    detail=f"Кнопка с ID '{button_data.button_id}' уже существует"
                )
        except ButtonModel.DoesNotExist:
            pass

        # Создаем новую кнопку
        success = create_button(
            button_id=button_data.button_id,
            text=button_data.text,
            url=button_data.url,
            category=button_data.category,
            description=button_data.description,
            is_visible=button_data.is_visible
        )

        if not success:
            raise HTTPException(status_code=500, detail="Ошибка при создании кнопки")

        return {"success": True, "message": f"Кнопка '{button_data.button_id}' успешно создана"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании кнопки: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании кнопки: {str(e)}") from e

@app.put("/api/button/{button_id}", tags=["Buttons"], dependencies=[Depends(verify_api_key)])
async def update_button_api(button_id: str, button_data: ButtonUpdate):
    """Обновление кнопки бота."""
    try:
        # Проверяем существование кнопки
        try:
            ButtonModel.get(button_id)
        except ButtonModel.DoesNotExist:
            raise HTTPException(status_code=404, detail=f"Кнопка с ID '{button_id}' не найдена") from None
        # Собираем словарь обновлений (только непустые поля)
        updates = {"text": button_data.text}
        if button_data.url is not None:
            updates["url"] = button_data.url
        if button_data.category is not None:
            updates["category"] = button_data.category
        if button_data.description is not None:
            updates["description"] = button_data.description
        if button_data.is_visible is not None:
            updates["is_visible"] = button_data.is_visible

        # Выполняем обновление
        success = update_button(button_id, **updates)

        if success:
            return {"success": True, "message": f"Кнопка '{button_id}' успешно обновлена"}
        else:
            raise HTTPException(status_code=500, detail="Ошибка при обновлении кнопки")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при обновлении кнопки '{button_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении кнопки: {str(e)}") from e

@app.delete("/api/button/{button_id}", tags=["Buttons"], dependencies=[Depends(verify_api_key)])
async def delete_button(button_id: str):
    """Удаление кнопки бота."""
    try:
        # Проверяем существование кнопки
        try:
            button = ButtonModel.get(button_id)
        except ButtonModel.DoesNotExist:
            raise HTTPException(status_code=404, detail=f"Кнопка с ID '{button_id}' не найдена") from None
        # Удаляем кнопку
        button.delete()

        return {"success": True, "message": f"Кнопка '{button_id}' успешно удалена"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при удалении кнопки '{button_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении кнопки: {str(e)}") from e

# Подключаем дополнительные API роутеры
# API для платежей Stripe
# app.include_router(stripe_router)

# API для аналитики
app.include_router(analytics_router)

# Регистрируем обработчик ошибок для мини-приложения
app.exception_handler(Exception)(handle_mini_app_error)

# API для мини-приложения Telegram
app.include_router(mini_app_api)

# Запуск сервера
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("fastapi_app:app", host="0.0.0.0", port=5001, reload=False)
