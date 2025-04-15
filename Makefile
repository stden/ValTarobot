STAGE ?= prod
AWS_REGION ?= $(shell aws configure get region)
AWS_ACCOUNT_ID ?= $(shell aws sts get-caller-identity --query "Account" --output text)
FUNCTION_NAME = tarot-bot-lambda-$(STAGE)
BUCKET_NAME = tarot-bot-deployment-$(AWS_ACCOUNT_ID)-$(AWS_REGION)-$(STAGE)
API_ID ?= # Заполните это значение для обновления webhook
PACKAGE_FILE = lambda_package.zip

check-env:
        @if [ -z "$(TELEGRAM_BOT_TOKEN)" ]; then \
                echo "Error: TELEGRAM_BOT_TOKEN is not set"; \
                exit 1; \
        fi
        @if [ -z "$(OPENAI_API_KEY)" ]; then \
                echo "Error: OPENAI_API_KEY is not set"; \
                exit 1; \
        fi
        @if [ -z "$(AWS_REGION)" ]; then \
                echo "Error: AWS_REGION is not set"; \
                exit 1; \
        fi

create-package:
        @echo "Creating Lambda package..."
        @python deploy_to_lambda.py --function-name $(FUNCTION_NAME) --stage $(STAGE) --output $(PACKAGE_FILE) --package-only

init-database:
        @echo "Initializing all database data..."
        @python init_dynamodb_data.py --all

init-tables:
        @echo "Creating database tables..."
        @python init_dynamodb_data.py --tables

init-cards:
        @echo "Loading Tarot cards data..."
        @python init_dynamodb_data.py --cards

init-texts:
        @echo "Loading bot texts..."
        @python init_dynamodb_data.py --texts

init-prompts:
        @echo "Creating sample OpenAI prompts..."
        @python init_dynamodb_data.py --prompts

update-missing-texts:
        @echo "Adding missing bot texts..."
        @python add_missing_bot_texts.py --add

update-text-descriptions:
        @echo "Updating bot text descriptions..."
        @python update_bot_text_descriptions.py --all

list-missing-descriptions:
        @echo "Listing missing text descriptions..."
        @python update_bot_text_descriptions.py --list-missing

deploy-full: check-env create-package init-database
        @echo "Deploying Lambda function with webhook update..."
        @python deploy_to_lambda.py --function-name $(FUNCTION_NAME) --stage $(STAGE) --output $(PACKAGE_FILE) \
                --region $(AWS_REGION) --api-id $(API_ID)

deploy-code-only: check-env create-package
        @echo "Deploying Lambda function code only..."
        @python deploy_to_lambda.py --function-name $(FUNCTION_NAME) --stage $(STAGE) --output $(PACKAGE_FILE) \
                --region $(AWS_REGION)

test-webhook:
        @if [ -z "$(API_ID)" ]; then \
                echo "Error: API_ID is not set"; \
                exit 1; \
        fi
        @echo "Testing webhook URL..."
        @echo "https://$(API_ID).execute-api.$(AWS_REGION).amazonaws.com/$(STAGE)/"
        @curl -s -X POST "https://api.telegram.org/bot$(TELEGRAM_BOT_TOKEN)/getWebhookInfo" | jq

check-logs:
        @echo "Checking Lambda logs for the last hour..."
        @python lambda_logs.py --region $(AWS_REGION) get --function $(FUNCTION_NAME) --hours 1 --limit 20

analyze-logs:
        @echo "Analyzing Lambda logs for the last 24 hours..."
        @python lambda_logs.py --region $(AWS_REGION) analyze --function $(FUNCTION_NAME) --hours 24

create-log-dashboard:
        @echo "Creating log dashboard..."
        @if [ ! -d "lambda_reports" ]; then mkdir lambda_reports; fi
        @python lambda_logs_dashboard.py --region $(AWS_REGION) --functions $(FUNCTION_NAME) --hours 24 --output lambda_reports

clean:
        @echo "Cleaning up..."
        @rm -f $(PACKAGE_FILE)

.PHONY: check-env create-package init-database init-tables init-cards init-texts init-prompts update-missing-texts update-text-descriptions list-missing-descriptions deploy-full deploy-code-only test-webhook check-logs analyze-logs create-log-dashboard clean