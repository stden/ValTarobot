"""
Router for OpenAI prompts API endpoints.
This module provides API endpoints for managing OpenAI prompts.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from api_routers.auth import verify_api_key
from dynamo_models import OpenAIPromptModel

# Setup logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["OpenAI Prompts"])

# Models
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

# Endpoints
@router.get("/openai-prompts")
async def get_openai_prompts():
    """Получение всех промптов OpenAI."""
    try:
        # Получаем все промпты из DynamoDB
        prompts = OpenAIPromptModel.get_all_prompts()
        return prompts
    except Exception as e:
        logger.error(f"Ошибка при получении промптов OpenAI: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении промптов: {str(e)}") from e
@router.get("/openai-prompt/{prompt_id}")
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
@router.post("/openai-prompt", dependencies=[Depends(verify_api_key)])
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
@router.put("/openai-prompt/{prompt_id}", dependencies=[Depends(verify_api_key)])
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
@router.delete("/openai-prompt/{prompt_id}", dependencies=[Depends(verify_api_key)])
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
