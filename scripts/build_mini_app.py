#!/usr/bin/env python3
"""
Скрипт для сборки Svelte мини-приложения для Telegram.
"""
import os
import logging
import subprocess
import shutil
from pathlib import Path

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Пути
MINI_APP_DIR = 'mini-app'
DIST_DIR = os.path.join(MINI_APP_DIR, 'dist')

def ensure_node_modules():
    """
    Проверяет наличие node_modules и устанавливает зависимости при необходимости.
    """
    node_modules_path = os.path.join(MINI_APP_DIR, 'node_modules')
    
    if not os.path.exists(node_modules_path):
        logger.info("Установка зависимостей мини-приложения...")
        try:
            subprocess.run(
                ["npm", "install"], 
                cwd=MINI_APP_DIR, 
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            logger.info("Зависимости установлены успешно")
        except subprocess.CalledProcessError as e:
            logger.error(f"Ошибка при установке зависимостей: {e}")
            logger.error(f"STDOUT: {e.stdout.decode('utf-8')}")
            logger.error(f"STDERR: {e.stderr.decode('utf-8')}")
            return False
        except Exception as e:
            logger.error(f"Неизвестная ошибка при установке зависимостей: {e}")
            return False
    
    return True

def build_app():
    """
    Выполняет сборку Svelte приложения.
    """
    logger.info("Сборка мини-приложения...")
    
    try:
        # Очищаем директорию dist, если она существует
        if os.path.exists(DIST_DIR):
            shutil.rmtree(DIST_DIR)
            logger.info(f"Удалена директория {DIST_DIR}")
        
        # Выполняем сборку
        result = subprocess.run(
            ["npm", "run", "build"], 
            cwd=MINI_APP_DIR, 
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        logger.info("Сборка успешно завершена")
        logger.debug(f"STDOUT: {result.stdout.decode('utf-8')}")
        
        # Проверяем, что директория dist создана
        if not os.path.exists(DIST_DIR):
            logger.error(f"Директория {DIST_DIR} не создана после сборки")
            return False
        
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Ошибка при сборке приложения: {e}")
        logger.error(f"STDOUT: {e.stdout.decode('utf-8')}")
        logger.error(f"STDERR: {e.stderr.decode('utf-8')}")
        return False
    except Exception as e:
        logger.error(f"Неизвестная ошибка при сборке приложения: {e}")
        return False

def main():
    """
    Основная функция скрипта.
    """
    # Проверяем, существует ли директория mini-app
    if not os.path.exists(MINI_APP_DIR):
        logger.error(f"Директория {MINI_APP_DIR} не найдена")
        return False
    
    # Проверяем наличие package.json
    if not os.path.exists(os.path.join(MINI_APP_DIR, 'package.json')):
        logger.error(f"Файл package.json не найден в {MINI_APP_DIR}")
        return False
    
    # Проверяем/устанавливаем зависимости
    if not ensure_node_modules():
        logger.error("Не удалось установить зависимости")
        return False
    
    # Выполняем сборку
    if not build_app():
        logger.error("Не удалось выполнить сборку приложения")
        return False
    
    logger.info("Мини-приложение успешно собрано и готово к использованию")
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        logger.error("Сборка мини-приложения завершилась с ошибками")
        exit(1)
    else:
        logger.info("Сборка мини-приложения успешно завершена")
        exit(0)