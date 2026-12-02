#!/usr/bin/env python3
"""
Скрипт для запуска всех тестов с отчётом о покрытии кода.
"""
import subprocess
import os
import sys


def run_tests():
    """
    Запускает все тесты с отчётом о покрытии кода.

    Returns:
        int: Код возврата. 0 в случае успеха, иначе не 0.
    """
    print("Запуск тестов с отчётом о покрытии кода...")

    # Определение путей для исключений из отчёта о покрытии
    exclude_paths = [
        "*/tests/*",
        "*/venv/*",
        "*/.*/",
        "run_tests.py",
        "setup.py",
        "conftest.py.bak",
        "tests/conftest_root.py",
        "deploy_*.py",
        "add_*.py",
        "check_*.py",
        "create_*.py",
        "fix_*.py",
        "init_*.py",
        "initialize_*.py",
        "migrate_*.py",
    ]

    # Формирование команды pytest
    cmd = [
        "python", "-m", "pytest",
        "-v",
        "tests/",  # Указываем директорию с тестами
        "--cov=.",
        f"--cov-config=.coveragerc",
        "--cov-report=term",
        "--cov-report=html",
    ]

    # Параметры исключения уже указаны в .coveragerc, нет необходимости дублировать их в командной строке

    # Запуск тестов
    try:
        result = subprocess.run(cmd, check=False)

        # Вывод информации о результатах
        if result.returncode == 0:
            print("\n✅ Все тесты прошли успешно!")
            print(f"📊 Отчёт о покрытии кода доступен в директории htmlcov/")
            print("   Откройте htmlcov/index.html в браузере для просмотра подробного отчёта")
        else:
            print("\n❌ Некоторые тесты завершились с ошибками.")
            print("   Проверьте вывод выше для получения подробной информации.")

        return result.returncode

    except Exception as e:
        print(f"\n❌ Ошибка при выполнении тестов: {e}")
        return 1


def create_coveragerc():
    """
    Создаёт файл конфигурации .coveragerc, если он не существует.
    """
    if not os.path.exists(".coveragerc"):
        with open(".coveragerc", "w") as f:
            f.write("""[run]
source = .
omit = 
    */tests/*
    */venv/*
    */.git/*
    run_tests.py
    setup.py
    conftest.py.bak
    tests/conftest_root.py
    deploy_*.py
    add_*.py
    check_*.py
    create_*.py
    fix_*.py
    init_*.py
    initialize_*.py
    migrate_*.py

[report]
exclude_lines =
    pragma: no cover
    def __repr__
    raise NotImplementedError
    if __name__ == .__main__.:
    pass
    raise ImportError
    except ImportError:
    def main():
""")


if __name__ == "__main__":
    create_coveragerc()
    sys.exit(run_tests())
