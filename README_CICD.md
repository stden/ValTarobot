# Непрерывная интеграция и доставка (CI/CD) с GitHub Actions

В этом документе описывается настройка CI/CD для Telegram-бота Таро с использованием GitHub Actions.

## Обзор конфигурации CI/CD

Настроены следующие GitHub Actions workflows:

1. **Test Workflow** (`.github/workflows/test.yml`):
   - Запускается при каждом push в ветки main, master, development
   - Запускается при каждом pull request в ветки main, master
   - Выполняет юнит-тесты с использованием pytest
   - Проверяет код на наличие ошибок с помощью flake8
   - Формирует отчет о покрытии кода тестами

2. **Deploy Workflow** (`.github/workflows/deploy.yml`):
   - Запускается при каждом push в ветки main, master
   - Может быть запущен вручную с выбором среды (production/staging)
   - Развертывает приложение в AWS Lambda
   - Настраивает веб-хуки для Telegram

3. **Deploy to Elastic Beanstalk Workflow** (`.github/workflows/deploy-eb.yml`):
   - Запускается при каждом push в ветки main-eb, master-eb
   - Может быть запущен вручную с выбором среды (production/staging)
   - Развертывает приложение в AWS Elastic Beanstalk

## Необходимые секреты для GitHub

Для корректной работы CI/CD необходимо настроить следующие секреты в репозитории GitHub:

| Секрет | Описание |
|--------|----------|
| `AWS_ACCESS_KEY_ID` | ID ключа доступа к AWS |
| `AWS_SECRET_ACCESS_KEY` | Секретный ключ доступа к AWS |
| `AWS_REGION` | Регион AWS (например, eu-north-1) |
| `TELEGRAM_BOT_TOKEN` | Токен Telegram бота |
| `OPENAI_API_KEY` | API ключ OpenAI |
| `LAMBDA_FUNCTION_NAME` | Имя Lambda-функции (опционально) |

## Как настроить

1. Перейдите в настройки репозитория на GitHub: `Settings` -> `Secrets and variables` -> `Actions`
2. Нажмите `New repository secret` и добавьте все необходимые секреты

## Ручной запуск деплоя

Для ручного запуска деплоя:

1. Перейдите на вкладку `Actions` в репозитории
2. Выберите нужный workflow (Deploy или Deploy to Elastic Beanstalk)
3. Нажмите `Run workflow`
4. Выберите ветку и укажите среду (production/staging)
5. Нажмите `Run workflow`

## Мониторинг деплоев

После запуска workflow вы можете отслеживать его статус на вкладке `Actions`. После успешного завершения:

1. **Lambda Deploy**: приложение будет доступно по URL API Gateway
2. **Elastic Beanstalk Deploy**: приложение будет доступно по URL Elastic Beanstalk

## Ветки для разных типов деплоя

- Для деплоя в Lambda используйте ветки `main` или `master`
- Для деплоя в Elastic Beanstalk используйте ветки `main-eb` или `master-eb`
- Для тестирования и разработки используйте ветку `development`

## Примечания по безопасности

- Никогда не коммитьте секреты напрямую в репозиторий
- Используйте секреты GitHub для хранения чувствительной информации
- Ограничьте права доступа к секретам только необходимым людям
- Регулярно обновляйте ключи доступа к AWS