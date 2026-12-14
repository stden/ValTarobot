# BDD Тесты ValTarobot

Этот каталог содержит BDD (Behavior-Driven Development) тесты для проекта ValTarobot, написанные с использованием фреймворка Behave на языке Gherkin.

## Структура тестов

### Feature файлы

- **user_registration.feature** - Регистрация пользователей
  - Первый запуск бота
  - Повторный запуск
  - Регистрация премиум пользователей

- **daily_reading.feature** - Карта дня
  - Получение первой карты дня
  - Повторный запрос в тот же день
  - Карта дня для премиум пользователей

- **complex_reading.feature** - Комплексные расклады
  - Расклад "Три карты"
  - Кельтский крест (10 карт)
  - Расклады с аналитическими вопросами
  - Обработка ошибок OpenAI

- **reading_history.feature** - История раскладов
  - Просмотр истории
  - Детали расклада
  - Пагинация
  - Фильтрация по типу

- **payments.feature** - Платежи и премиум
  - Просмотр тарифов
  - Оформление подписки
  - Обработка платежей Stripe
  - Продление и возврат

- **admin_panel.feature** - Административная панель
  - Авторизация
  - Управление текстами и картами
  - Статистика
  - Управление промптами

- **mini_app.feature** - Telegram Mini App
  - Запуск приложения
  - Расклады через Mini App
  - История и профиль
  - Оформление премиум

- **database.feature** - Работа с PostgreSQL
  - Инициализация БД
  - Миграция из DynamoDB
  - Создание записей
  - Обработка ошибок
  - Оптимизация запросов

- **error_handling.feature** - Обработка ошибок
  - Ошибки подключения к БД
  - Ошибки OpenAI API
  - Ошибки платежей
  - Восстановление после сбоев

## Установка зависимостей

```bash
pip install behave
```

Behave уже включен в requirements.txt, но может быть установлен отдельно:

```bash
pip install behave pytest-bdd
```

## Запуск тестов

### Запуск всех тестов

```bash
behave
```

### Запуск конкретного feature файла

```bash
behave features/user_registration.feature
```

### Запуск конкретного сценария

```bash
behave features/daily_reading.feature -n "Получение первой карты дня"
```

### Запуск с тегами

```bash
# Запустить только критичные тесты
behave --tags=critical

# Исключить медленные тесты
behave --tags=-slow
```

### Запуск с подробным выводом

```bash
behave --verbose
```

## Настройка тестовой среды

### Тестовая база данных

Тесты используют отдельную тестовую базу данных. Создайте её:

```bash
sudo -u postgres createdb tarobot_test
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE tarobot_test TO tarobot;"
```

### Переменные окружения

Создайте `.env.test` файл:

```bash
DATABASE_URL=postgresql://tarobot:BC3dEDw1JQKXycaU84YD@localhost:5432/tarobot_test
USE_POSTGRESQL=True
TELEGRAM_TOKEN=test_token
OPENAI_API_KEY=test_key
STRIPE_API_KEY=test_stripe_key
```

## Написание новых тестов

### Структура feature файла

```gherkin
# language: ru
Функция: Название функциональности
  Как <роль>
  Я хочу <действие>
  Чтобы <цель>

  Предыстория:
    Дано начальные условия

  Сценарий: Название сценария
    Дано контекст
    Когда действие
    Тогда ожидаемый результат
```

### Пример сценария

```gherkin
Сценарий: Получение карты дня
  Дано пользователь зарегистрирован в боте
  И у пользователя нет карты на сегодня
  Когда пользователь отправляет команду /daily
  Тогда бот случайным образом выбирает одну карту
  И бот отправляет изображение карты
  И расклад сохраняется в базе данных
```

### Создание новых шагов

Добавьте шаги в `features/steps/`:

```python
from behave import given, when, then

@given('пользователь зарегистрирован в боте')
def step_user_registered(context):
    # Реализация шага
    pass

@when('пользователь отправляет команду /daily')
def step_send_daily_command(context):
    # Реализация шага
    pass

@then('бот случайным образом выбирает одну карту')
def step_bot_selects_card(context):
    # Реализация шага
    pass
```

## Best Practices

1. **Используйте русский язык** для описания сценариев (более понятно для бизнеса)
2. **Пишите декларативные, а не императивные шаги**
   - ✅ "Дано пользователь зарегистрирован"
   - ❌ "Дано я открываю форму и ввожу данные и нажимаю кнопку"

3. **Избегайте дублирования шагов** - используйте повторно существующие

4. **Тестируйте поведение, а не реализацию**

5. **Используйте таблицы для множественных данных**
   ```gherkin
   И бот показывает кнопки:
     | Кнопка        |
     | Карта дня     |
     | Расклады      |
   ```

## CI/CD Integration

Добавьте в GitHub Actions:

```yaml
- name: Run BDD Tests
  run: |
    behave --format json --outfile reports/behave.json
    behave --format html --outfile reports/behave.html
```

## Отчеты

Behave генерирует отчеты в различных форматах:

```bash
# JSON отчет
behave --format json --outfile report.json

# HTML отчет
behave --format html --outfile report.html

# JUnit XML (для CI)
behave --junit --junit-directory reports/
```

## Troubleshooting

### Проблемы с подключением к БД

Убедитесь что:
1. PostgreSQL запущен: `sudo systemctl status postgresql`
2. База tarobot_test создана
3. Пользователь tarobot имеет права доступа

### Ошибки импорта модулей

Проверьте PYTHONPATH:
```bash
export PYTHONPATH=/srv/ValTarobot:$PYTHONPATH
behave
```

## Дополнительная информация

- [Behave документация](https://behave.readthedocs.io/)
- [Gherkin синтаксис](https://cucumber.io/docs/gherkin/)
- [BDD лучшие практики](https://cucumber.io/docs/bdd/)
