"""
Router for images API endpoints.
This module provides API endpoints for managing images.
"""
import logging
from typing import Optional, Dict, Any
from io import BytesIO

from fastapi import APIRouter, HTTPException, Depends, File, UploadFile, Form, Query
from fastapi.responses import JSONResponse

from s3_utils import upload_fileobj, ensure_bucket_exists, check_s3_connection, list_images
from config import USE_S3_FOR_IMAGES, S3_BUCKET_NAME
from api_routers.auth import verify_api_key

# Setup logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["Images"])

# Endpoints
@router.post("/upload-image", dependencies=[Depends(verify_api_key)])
async def upload_image(file: UploadFile = File(...), folder: Optional[str] = Form("images")):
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
        extension = filename.split('.')[-1] if '.' in filename else 'jpg'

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
        )

@router.get("/images", dependencies=[Depends(verify_api_key)])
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
        )