# Makefile для автоматизации процесса развертывания Telegram-бота в AWS Lambda

# Переменные по умолчанию
STAGE ?= dev
AWS_REGION ?= $(shell aws configure get region)
AWS_ACCOUNT_ID ?= $(shell aws sts get-caller-identity --query "Account" --output text)
STACK_NAME = tarot-bot-stack-$(STAGE)
BUCKET_NAME = tarot-bot-deployment-$(AWS_ACCOUNT_ID)-$(AWS_REGION)-$(STAGE)
FUNCTION_NAME = tarot-bot-$(STAGE)
REQUIREMENTS_FILE = requirements-lambda.txt
PACKAGE_FILE = lambda_package.zip

# Путь к Python
PYTHON = python3

# Проверяем, установлены ли необходимые переменные окружения
check-env:
	@if [ -z "$(TELEGRAM_BOT_TOKEN)" ]; then \
		echo "Error: TELEGRAM_BOT_TOKEN is not set"; \
		exit 1; \
	fi
	@if [ -z "$(OPENAI_API_KEY)" ]; then \
		echo "Error: OPENAI_API_KEY is not set"; \
		exit 1; \
	fi

# Создаем S3-бакет для развертывания
create-bucket:
	@echo "Creating S3 bucket $(BUCKET_NAME)..."
	@aws s3api head-bucket --bucket $(BUCKET_NAME) 2>/dev/null || \
		aws s3 mb s3://$(BUCKET_NAME) --region $(AWS_REGION)

# Создаем пустой ZIP-архив для начального создания Lambda-функции
create-initial-package:
	@echo "Creating initial package..."
	@zip -r lambda_package_initial.zip lambda_function.py
	@aws s3 cp lambda_package_initial.zip s3://$(BUCKET_NAME)/tarot-bot/initial.zip

# Создаем CloudFormation стек
create-stack: check-env create-bucket create-initial-package
	@echo "Creating CloudFormation stack $(STACK_NAME)..."
	@aws cloudformation create-stack \
		--stack-name $(STACK_NAME) \
		--template-body file://cloudformation-template.yaml \
		--capabilities CAPABILITY_IAM \
		--parameters \
			ParameterKey=BotToken,ParameterValue=$(TELEGRAM_BOT_TOKEN) \
			ParameterKey=OpenAIApiKey,ParameterValue=$(OPENAI_API_KEY) \
			ParameterKey=Stage,ParameterValue=$(STAGE) \
			ParameterKey=WebhookUrl,ParameterValue=https://example.com \
			ParameterKey=DeploymentBucket,ParameterValue=$(BUCKET_NAME) \
			ParameterKey=DeploymentPackage,ParameterValue=tarot-bot/initial.zip
	@echo "Waiting for stack creation..."
	@aws cloudformation wait stack-create-complete --stack-name $(STACK_NAME)
	@echo "Stack created successfully."

# Обновляем CloudFormation стек
update-stack: check-env
	@echo "Updating CloudFormation stack $(STACK_NAME)..."
	@aws cloudformation update-stack \
		--stack-name $(STACK_NAME) \
		--template-body file://cloudformation-template.yaml \
		--capabilities CAPABILITY_IAM \
		--parameters \
			ParameterKey=BotToken,ParameterValue=$(TELEGRAM_BOT_TOKEN) \
			ParameterKey=OpenAIApiKey,ParameterValue=$(OPENAI_API_KEY) \
			ParameterKey=Stage,ParameterValue=$(STAGE) \
			ParameterKey=WebhookUrl,UsePreviousValue=true \
			ParameterKey=DeploymentBucket,UsePreviousValue=true \
			ParameterKey=DeploymentPackage,UsePreviousValue=true
	@echo "Waiting for stack update..."
	@aws cloudformation wait stack-update-complete --stack-name $(STACK_NAME)
	@echo "Stack updated successfully."

# Получаем информацию о стеке
stack-info:
	@echo "Getting information about stack $(STACK_NAME)..."
	@aws cloudformation describe-stacks --stack-name $(STACK_NAME) --query "Stacks[0].Outputs" --output table

# Создаем пакет для Lambda
create-package:
	@echo "Creating package for Lambda..."
	@$(PYTHON) deploy_to_lambda.py \
		--function-name $(FUNCTION_NAME) \
		--bucket $(BUCKET_NAME) \
		--stage $(STAGE) \
		--requirements $(REQUIREMENTS_FILE) \
		--output $(PACKAGE_FILE) \
		--skip-upload \
		--skip-update \
		--skip-webhook

# Загружаем пакет в S3
upload-package: create-package
	@echo "Uploading package to S3..."
	@aws s3 cp $(PACKAGE_FILE) s3://$(BUCKET_NAME)/tarot-bot/$(FUNCTION_NAME)_$(shell date +%s).zip

# Обновляем код Lambda-функции
update-lambda: upload-package
	@echo "Updating Lambda function..."
	@PACKAGE_KEY=$$(aws s3 ls s3://$(BUCKET_NAME)/tarot-bot/ --recursive | sort -r | head -n 1 | awk '{print $$4}') && \
		aws lambda update-function-code \
			--function-name $(FUNCTION_NAME) \
			--s3-bucket $(BUCKET_NAME) \
			--s3-key $$PACKAGE_KEY \
			--publish

# Настраиваем вебхук для Telegram-бота
setup-webhook:
	@echo "Setting up webhook for Telegram bot..."
	@WEBHOOK_URL=$$(aws cloudformation describe-stacks --stack-name $(STACK_NAME) --query "Stacks[0].Outputs[?OutputKey=='WebhookUrl'].OutputValue" --output text) && \
		TELEGRAM_BOT_TOKEN=$(TELEGRAM_BOT_TOKEN) $(PYTHON) setup_webhook.py --set $$WEBHOOK_URL --allowed-updates message callback_query

# Проверяем информацию о вебхуке
webhook-info:
	@echo "Getting webhook information..."
	@TELEGRAM_BOT_TOKEN=$(TELEGRAM_BOT_TOKEN) $(PYTHON) setup_webhook.py --info

# Удаляем вебхук
delete-webhook:
	@echo "Deleting webhook..."
	@TELEGRAM_BOT_TOKEN=$(TELEGRAM_BOT_TOKEN) $(PYTHON) setup_webhook.py --delete

# Запускаем локальный эмулятор Lambda
run-local:
	@echo "Running local Lambda emulator..."
	@$(PYTHON) test_lambda_locally.py --host 0.0.0.0 --port 8080

# Полное развертывание: создание стека, пакета и настройка вебхука
deploy: create-stack update-lambda setup-webhook webhook-info
	@echo "Deployment completed successfully."

# Обновление: обновление кода Lambda и настройка вебхука
update: update-lambda setup-webhook webhook-info
	@echo "Update completed successfully."

# Очищаем S3-бакет
clean-bucket:
	@echo "Cleaning S3 bucket $(BUCKET_NAME)..."
	@aws s3 rm s3://$(BUCKET_NAME) --recursive

# Удаляем стек
delete-stack: delete-webhook
	@echo "Deleting CloudFormation stack $(STACK_NAME)..."
	@aws cloudformation delete-stack --stack-name $(STACK_NAME)
	@echo "Waiting for stack deletion..."
	@aws cloudformation wait stack-delete-complete --stack-name $(STACK_NAME)
	@echo "Stack deleted successfully."

# Полное удаление ресурсов
cleanup: delete-stack clean-bucket
	@echo "Cleanup completed successfully."

# Вывод справки
help:
	@echo "Available targets:"
	@echo "  make create-stack    - Create CloudFormation stack"
	@echo "  make update-stack    - Update CloudFormation stack"
	@echo "  make stack-info      - Get information about the stack"
	@echo "  make create-package  - Create Lambda package"
	@echo "  make upload-package  - Upload package to S3"
	@echo "  make update-lambda   - Update Lambda function code"
	@echo "  make setup-webhook   - Set up Telegram webhook"
	@echo "  make webhook-info    - Get webhook information"
	@echo "  make delete-webhook  - Delete webhook"
	@echo "  make run-local       - Run local Lambda emulator"
	@echo "  make deploy          - Full deployment"
	@echo "  make update          - Update Lambda code and webhook"
	@echo "  make clean-bucket    - Clean S3 bucket"
	@echo "  make delete-stack    - Delete CloudFormation stack"
	@echo "  make cleanup         - Full cleanup"
	@echo "  make help            - Show this help"
	@echo ""
	@echo "Environment variables:"
	@echo "  STAGE                - Deployment stage (dev, test, prod)"
	@echo "  AWS_REGION           - AWS region"
	@echo "  TELEGRAM_BOT_TOKEN   - Telegram bot token"
	@echo "  OPENAI_API_KEY       - OpenAI API key"

.PHONY: check-env create-bucket create-initial-package create-stack update-stack stack-info create-package upload-package update-lambda setup-webhook webhook-info delete-webhook run-local deploy update clean-bucket delete-stack cleanup help