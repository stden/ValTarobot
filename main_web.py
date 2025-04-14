import os
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import logging
from typing import Dict, List, Optional, Any

# Используем DynamoDB модули
from dynamo_models import init_dynamodb, BotTextModel, OpenAIPromptModel
from dynamo_bot_texts import get_all_texts, update_text

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаем приложение FastAPI
app = FastAPI(title="Tarot Bot Admin Panel")

# Создаем директорию templates, если она еще не существует
os.makedirs("templates", exist_ok=True)

# Настраиваем шаблоны Jinja2
templates = Jinja2Templates(directory="templates")

# Инициализируем базу данных при старте
@app.on_event("startup")
async def startup_db_client():
    init_dynamodb()
    logger.info("База данных инициализирована")

# Модель для обновления текста бота
class BotTextUpdate(BaseModel):
    text: str

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница приложения."""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/bot-texts")
async def get_bot_texts():
    """API для получения всех текстов бота."""
    # Получаем все тексты из DynamoDB
    texts_dict = get_all_texts()
    
    # Получаем списки текстов с их описаниями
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

@app.get("/api/bot-text/key/{key}")
async def get_bot_text_by_key(key: str):
    """API для получения конкретного текста бота по ключу."""
    try:
        bot_text = BotTextModel.get(key)
        return {
            "key": bot_text.key, 
            "text": bot_text.text,
            "description": bot_text.description if hasattr(bot_text, 'description') else None
        }
    except BotTextModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Текст с ключом '{key}' не найден")

@app.put("/api/bot-text/key/{key}")
async def update_bot_text_by_key(key: str, text_update: BotTextUpdate):
    """API для обновления текста бота по ключу."""
    success = update_text(key, text_update.text)
    
    if success:
        return {"success": True, "message": f"Текст для ключа '{key}' успешно обновлен"}
    else:
        raise HTTPException(status_code=404, detail=f"Текст с ключом '{key}' не найден или произошла ошибка при обновлении")

# Модели для работы с промптами OpenAI
class OpenAIPromptCreate(BaseModel):
    prompt_id: str
    system_prompt: Optional[str] = None
    user_prompt_template: str
    description: Optional[str] = None
    max_tokens: int = 500
    temperature: float = 0.7
    
class OpenAIPromptUpdate(BaseModel):
    system_prompt: Optional[str] = None
    user_prompt_template: Optional[str] = None
    description: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None

@app.get("/api/openai-prompts")
async def get_openai_prompts():
    """API для получения всех промптов OpenAI."""
    try:
        # Получаем все промпты из DynamoDB
        prompts = OpenAIPromptModel.get_all_prompts()
        return prompts
    except Exception as e:
        logger.error(f"Ошибка при получении промптов OpenAI: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении промптов: {str(e)}")

@app.get("/api/openai-prompt/{prompt_id}")
async def get_openai_prompt(prompt_id: str):
    """API для получения конкретного промпта OpenAI по ID."""
    try:
        prompt = OpenAIPromptModel.get_prompt(prompt_id)
        if prompt is None:
            raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден")
        return prompt
    except OpenAIPromptModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден")
    except Exception as e:
        logger.error(f"Ошибка при получении промпта '{prompt_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении промпта: {str(e)}")

@app.post("/api/openai-prompt")
async def create_openai_prompt(prompt_data: OpenAIPromptCreate):
    """API для создания нового промпта OpenAI."""
    try:
        # Проверяем, существует ли промпт с таким ID
        existing_prompt = OpenAIPromptModel.get_prompt(prompt_data.prompt_id)
        if existing_prompt is not None:
            raise HTTPException(status_code=400, detail=f"Промпт с ID '{prompt_data.prompt_id}' уже существует")
        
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
        raise HTTPException(status_code=500, detail=f"Ошибка при создании промпта: {str(e)}")

@app.put("/api/openai-prompt/{prompt_id}")
async def update_openai_prompt(prompt_id: str, prompt_data: OpenAIPromptUpdate):
    """API для обновления промпта OpenAI."""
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
        raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден")
    except Exception as e:
        logger.error(f"Ошибка при обновлении промпта '{prompt_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении промпта: {str(e)}")

@app.delete("/api/openai-prompt/{prompt_id}")
async def delete_openai_prompt(prompt_id: str):
    """API для удаления промпта OpenAI."""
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
        raise HTTPException(status_code=404, detail=f"Промпт с ID '{prompt_id}' не найден")
    except Exception as e:
        logger.error(f"Ошибка при удалении промпта '{prompt_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении промпта: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main_web:app", host="0.0.0.0", port=5000, reload=True)