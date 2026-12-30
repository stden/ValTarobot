# Архитектура системы ValTarobot

В этом документе представлены диаграммы, описывающие архитектуру системы ValTarobot, включая структуру взаимодействия компонентов, технологический стек и схему обработки данных.

## Структура взаимодействия компонентов

```mermaid
graph TD
    User[Пользователь] --> TelegramBot[Telegram Бот]
    User --> WebInterface[Веб-интерфейс]
    User --> MiniApp[Мини-приложение Telegram]
    
    TelegramBot --> BotHandlers[Обработчики команд бота]
    BotHandlers --> DynamoHandlers[Dynamo обработчики]
    
    WebInterface --> FastAPI[FastAPI приложение]
    MiniApp --> FastAPI
    
    FastAPI --> APIRouters[API роутеры]
    APIRouters --> StripeAPI[Stripe API]
    APIRouters --> AnalyticsAPI[Analytics API]
    APIRouters --> MiniAppAPI[Mini App API]
    
    FastAPI --> DynamoModels[Dynamo модели]
    DynamoHandlers --> DynamoModels
    
    DynamoModels --> DynamoDBManager[DynamoDB Manager]
    DynamoDBManager --> DynamoDB[(DynamoDB)]
    
    FastAPI --> S3Utils[S3 утилиты]
    S3Utils --> S3[(Amazon S3)]
    
    FastAPI --> OpenAI[OpenAI API]
    DynamoHandlers --> OpenAI
    
    subgraph "Внешние сервисы"
        DynamoDB
        S3
        OpenAI
        StripePayment[Stripe Payment]
    end
    
    StripeAPI --> StripePayment
```

## Технологический стек

```mermaid
graph TD
    Backend[Бэкенд] --> Python[Python]
    Python --> FastAPI[FastAPI]
    Python --> PythonTelegramBot[python-telegram-bot]
    Python --> Pydantic[Pydantic]
    Python --> PynamoDB[PynamoDB]
    Python --> Boto3[Boto3]
    Python --> OpenAILib[OpenAI]
    Python --> Uvicorn[Uvicorn]
    Python --> Gunicorn[Gunicorn]
    
    Frontend[Фронтенд] --> HTML[HTML]
    Frontend --> CSS[CSS]
    Frontend --> JavaScript[JavaScript]
    Frontend --> Svelte[Svelte]
    
    Database[База данных] --> DynamoDB[Amazon DynamoDB]
    
    Storage[Хранилище] --> S3[Amazon S3]
    
    ExternalServices[Внешние сервисы] --> OpenAIAPI[OpenAI API]
    ExternalServices --> StripeAPI[Stripe API]
    ExternalServices --> TelegramAPI[Telegram API]
    
    Deployment[Развертывание] --> Docker[Docker]
    Deployment --> AWS[AWS]
```

## Схема обработки данных

```mermaid
sequenceDiagram
    participant User as Пользователь
    participant TelegramBot as Telegram Бот
    participant FastAPI as FastAPI приложение
    participant DynamoDB as DynamoDB
    participant S3 as Amazon S3
    participant OpenAI as OpenAI API
    participant Stripe as Stripe API
    
    User->>TelegramBot: Отправка команды
    TelegramBot->>FastAPI: Обработка команды
    FastAPI->>DynamoDB: Запрос данных
    DynamoDB-->>FastAPI: Возврат данных
    
    alt Запрос карты Таро
        FastAPI->>DynamoDB: Получение карты
        DynamoDB-->>FastAPI: Данные карты
        FastAPI->>S3: Запрос изображения
        S3-->>FastAPI: URL изображения
        FastAPI->>TelegramBot: Отправка карты
        TelegramBot->>User: Отображение карты
    end
    
    alt Запрос толкования
        FastAPI->>OpenAI: Запрос толкования
        OpenAI-->>FastAPI: Толкование
        FastAPI->>DynamoDB: Сохранение толкования
        FastAPI->>TelegramBot: Отправка толкования
        TelegramBot->>User: Отображение толкования
    end
    
    alt Оплата услуг
        User->>TelegramBot: Запрос платной услуги
        TelegramBot->>FastAPI: Создание платежа
        FastAPI->>Stripe: Создание платежной сессии
        Stripe-->>FastAPI: URL платежа
        FastAPI->>TelegramBot: Отправка URL
        TelegramBot->>User: Отображение ссылки на оплату
        User->>Stripe: Оплата
        Stripe->>FastAPI: Webhook о успешной оплате
        FastAPI->>DynamoDB: Обновление статуса пользователя
        FastAPI->>TelegramBot: Уведомление об успешной оплате
        TelegramBot->>User: Подтверждение оплаты
    end
    
    alt Административный интерфейс
        User->>FastAPI: Доступ к админ-панели
        FastAPI->>DynamoDB: Запрос данных
        DynamoDB-->>FastAPI: Данные
        FastAPI->>User: Отображение админ-панели
        User->>FastAPI: Изменение данных
        FastAPI->>DynamoDB: Обновление данных
        DynamoDB-->>FastAPI: Подтверждение
        FastAPI->>User: Подтверждение изменений
    end
```

## Структура базы данных

```mermaid
erDiagram
    User ||--o{ Reading : имеет
    User {
        int telegram_id PK
        string username
        string first_name
        string last_name
        datetime created_at
        datetime last_reading_date
        boolean can_read_daily
    }
    
    Reading {
        string id PK
        int telegram_id FK
        string layout_type
        datetime timestamp
        string question
        string interpretation
    }
    
    Reading ||--o{ CardMap : содержит
    CardMap {
        string card_id FK
        string name
        string position
        boolean is_reversed
    }
    
    Card {
        string key PK
        string name
        string description
        string upright_meaning
        string reversed_meaning
        string image_url
    }
    
    BotText {
        string key PK
        string text
        string description
    }
    
    Button {
        string button_id PK
        string text
        string url
        string category
        string description
        boolean is_visible
    }
    
    OpenAIPrompt {
        string prompt_id PK
        string system_prompt
        string user_prompt_template
        string description
        int max_tokens
        float temperature
    }
```

## Процесс обработки запроса пользователя

```mermaid
flowchart TD
    Start[Запрос пользователя] --> BotCommand{Тип команды}
    
    BotCommand -->|Карта дня| CheckDaily{Доступна ли карта дня?}
    CheckDaily -->|Да| GetDailyCard[Получение карты дня]
    CheckDaily -->|Нет| ShowLimit[Показать ограничение]
    
    BotCommand -->|Случайная карта| GetRandomCard[Получение случайной карты]
    
    BotCommand -->|Расклад| LayoutType{Тип расклада}
    LayoutType -->|Бесплатный| GetFreeLayout[Получение бесплатного расклада]
    LayoutType -->|Платный| CheckPayment{Оплачено?}
    CheckPayment -->|Да| GetPaidLayout[Получение платного расклада]
    CheckPayment -->|Нет| CreatePayment[Создание платежа]
    CreatePayment --> SendPaymentLink[Отправка ссылки на оплату]
    
    GetDailyCard --> GenerateInterpretation[Генерация толкования]
    GetRandomCard --> GenerateInterpretation
    GetFreeLayout --> GenerateInterpretation
    GetPaidLayout --> GenerateDetailedInterpretation[Генерация детального толкования]
    
    GenerateInterpretation --> SaveReading[Сохранение чтения]
    GenerateDetailedInterpretation --> SaveReading
    
    SaveReading --> SendResponse[Отправка ответа пользователю]
    ShowLimit --> SendResponse
    SendPaymentLink --> End[Конец]
    
    SendResponse --> End
```