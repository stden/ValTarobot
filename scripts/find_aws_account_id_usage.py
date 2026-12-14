#!/usr/bin/env python3
"""
Скрипт для поиска и исправления неправильного использования параметра aws_account_id
в вызовах boto3.client() по всему проекту.
"""
import os
import sys
import re
import logging
from typing import List, Tuple

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Игнорируемые директории
IGNORED_DIRS = [
    ".cache",
    ".pythonlibs",
    "__pycache__",
    ".git",
    "venv",
    "node_modules",
]

def find_boto3_client_calls(file_path: str) -> List[Tuple[int, str]]:
    """
    Ищет вызовы boto3.client() в файле.
    
    Args:
        file_path: Путь к файлу Python
        
    Returns:
        List[Tuple[int, str]]: Список кортежей (номер строки, текст строки)
    """
    boto3_client_calls = []
    
    # Шаблон для поиска вызовов boto3.client()
    pattern = re.compile(r"boto3\.client\s*\(")
    
    with open(file_path, "r", encoding="utf-8") as file:
        lines = file.readlines()
        
        for i, line in enumerate(lines):
            if pattern.search(line):
                boto3_client_calls.append((i + 1, line.strip()))  # +1 для человекочитаемой нумерации строк
                
                # Проверяем следующие строки для многострочных вызовов
                j = i + 1
                nested_parentheses = line.count("(") - line.count(")")
                
                while j < len(lines) and nested_parentheses > 0:
                    next_line = lines[j]
                    nested_parentheses += next_line.count("(") - next_line.count(")")
                    boto3_client_calls.append((j + 1, next_line.strip()))
                    j += 1
    
    return boto3_client_calls

def find_boto3_client_with_aws_account_id(file_path: str) -> List[Tuple[int, str]]:
    """
    Ищет вызовы boto3.client() с параметром aws_account_id в файле.
    
    Args:
        file_path: Путь к файлу Python
        
    Returns:
        List[Tuple[int, str]]: Список кортежей (номер строки, текст строки)
    """
    suspicious_calls = []
    
    # Шаблон для поиска aws_account_id в вызовах
    pattern = re.compile(r"aws_account_id\s*=")
    
    boto3_calls = find_boto3_client_calls(file_path)
    for line_num, line_text in boto3_calls:
        if pattern.search(line_text):
            suspicious_calls.append((line_num, line_text))
    
    return suspicious_calls

def modify_boto3_client_call(file_path: str, line_num: int) -> bool:
    """
    Модифицирует вызов boto3.client() для удаления параметра aws_account_id.
    
    Args:
        file_path: Путь к файлу Python
        line_num: Номер строки для модификации
        
    Returns:
        bool: True, если файл был изменен, иначе False
    """
    with open(file_path, "r", encoding="utf-8") as file:
        lines = file.readlines()
    
    if line_num <= 0 or line_num > len(lines):
        logger.error(f"Недопустимый номер строки: {line_num}")
        return False
    
    # Ищем вызов boto3.client() и удаляем параметр aws_account_id
    line = lines[line_num - 1]
    
    # Исправление параметра aws_account_id
    pattern1 = re.compile(r"aws_account_id\s*=\s*[^,)]+")
    pattern2 = re.compile(r",\s*aws_account_id\s*=\s*[^,)]+")
    
    modified_line = pattern1.sub("", line)
    if modified_line == line:  # Если первый шаблон не сработал
        modified_line = pattern2.sub("", line)
    
    if modified_line != line:
        lines[line_num - 1] = modified_line
        with open(file_path, "w", encoding="utf-8") as file:
            file.writelines(lines)
        logger.info(f"Файл {file_path} изменен (строка {line_num})")
        return True
    
    logger.warning(f"Не удалось изменить строку {line_num} в файле {file_path}")
    return False

def scan_directory(root_dir: str = ".") -> List[str]:
    """
    Сканирует директорию и возвращает список всех файлов Python.
    
    Args:
        root_dir: Корневая директория для сканирования
        
    Returns:
        List[str]: Список путей к файлам Python
    """
    python_files = []
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Исключаем игнорируемые директории
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
        
        for filename in filenames:
            if filename.endswith(".py"):
                python_files.append(os.path.join(dirpath, filename))
    
    return python_files

def extract_code_patch(file_path: str, line_num: int, context: int = 3) -> str:
    """
    Извлекает фрагмент кода с указанным контекстом.
    
    Args:
        file_path: Путь к файлу Python
        line_num: Номер строки
        context: Количество строк контекста до и после
        
    Returns:
        str: Фрагмент кода с номерами строк
    """
    with open(file_path, "r", encoding="utf-8") as file:
        lines = file.readlines()
    
    start = max(0, line_num - 1 - context)
    end = min(len(lines), line_num + context)
    
    result = [f"{i+1:4d}: {lines[i]}" for i in range(start, end)]
    return "".join(result)

def main():
    """
    Основная функция скрипта.
    """
    logger.info("Начинаем поиск неправильных вызовов boto3.client()...")
    
    # Получаем список всех файлов Python
    python_files = scan_directory()
    logger.info(f"Найдено {len(python_files)} файлов Python")
    
    # Сканируем каждый файл
    found_issues = 0
    fixed_issues = 0
    
    for file_path in python_files:
        suspicious_calls = find_boto3_client_with_aws_account_id(file_path)
        
        if suspicious_calls:
            found_issues += len(suspicious_calls)
            logger.info(f"В файле {file_path} найдено {len(suspicious_calls)} подозрительных вызовов:")
            
            for line_num, line_text in suspicious_calls:
                logger.info(f"  Строка {line_num}: {line_text}")
                
                # Выводим контекст кода
                logger.info("Контекст кода:")
                logger.info(extract_code_patch(file_path, line_num))
                
                # Исправляем код автоматически или предлагаем исправление
                if "--fix" in sys.argv:
                    if modify_boto3_client_call(file_path, line_num):
                        fixed_issues += 1
                else:
                    logger.info("Предлагаемое исправление: удалить параметр aws_account_id")
    
    # Выводим итоги
    logger.info(f"Итоги сканирования:")
    logger.info(f"  Обработано файлов: {len(python_files)}")
    logger.info(f"  Найдено проблем: {found_issues}")
    
    if "--fix" in sys.argv:
        logger.info(f"  Исправлено проблем: {fixed_issues}")
    else:
        logger.info("Для автоматического исправления запустите скрипт с параметром --fix")
    
    return 0 if found_issues == 0 else 1

if __name__ == "__main__":
    sys.exit(main())