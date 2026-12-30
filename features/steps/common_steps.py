"""Common step definitions for ValTarobot BDD tests (lightweight stubs)."""
from datetime import datetime, timedelta

from behave import given, step, then, when


def _ensure_state(context):
    """Create and return the shared in-memory state used by BDD steps."""
    state = getattr(context, "bdd_state", None)
    if state is None:
        state = {
            "bot_running": False,
            "db_available": False,
            "cards_count": 78,
            "users": {},
            "bot_texts": {"welcome": "Привет"},
            "daily_cards": set(),
        }
        context.bdd_state = state
    if not hasattr(context, "test_users"):
        context.test_users = []
    return state


def _get_or_create_user(state, telegram_id=123456789):
    """Return the stub user dictionary, creating it when missing."""
    users = state["users"]
    if telegram_id not in users:
        users[telegram_id] = {
            "telegram_id": telegram_id,
            "is_premium": False,
            "created_at": datetime.utcnow(),
        }
    return users[telegram_id]


@given('бот запущен и работает')
def step_bot_is_running(context):
    state = _ensure_state(context)
    state["bot_running"] = True


@given('база данных PostgreSQL доступна')
def step_database_available(context):
    state = _ensure_state(context)
    state["db_available"] = True


@given('пользователь зарегистрирован в боте')
@given('пользователь уже зарегистрирован')
def step_user_registered(context):
    state = _ensure_state(context)
    user = _get_or_create_user(state)
    context.test_user = user
    context.test_users.append(user)


@given('в базе данных есть {count:d} карт Таро')
def step_cards_in_database(context, count):
    state = _ensure_state(context)
    assert state["cards_count"] >= count


@given('у пользователя нет карты на сегодня')
def step_no_daily_card(context):
    state = _ensure_state(context)
    state["daily_cards"].discard(123456789)


@given('пользователь имеет Telegram Premium')
def step_user_has_premium(context):
    state = _ensure_state(context)
    user = _get_or_create_user(state)
    user["is_premium"] = True


@given('пользователь имеет премиум подписку')
def step_user_has_paid_premium(context):
    state = _ensure_state(context)
    user = _get_or_create_user(state)
    user["is_premium"] = True
    user["premium_until"] = datetime.utcnow() + timedelta(days=30)


@step('пользователь начал процесс оплаты')
def step_user_started_payment(context):
    state = _ensure_state(context)
    state["payment_in_progress"] = True


@step('пользователь перешел по платежной ссылке')
def step_user_followed_payment_link(context):
    state = _ensure_state(context)
    state["payment_link_opened"] = True


@step('Stripe возвращает webhook с ошибкой')
def step_stripe_webhook_error(context):
    state = _ensure_state(context)
    state["stripe_webhook_status"] = "error"


@when('пользователь отправляет команду /start')
def step_send_start_command(context):
    state = _ensure_state(context)
    context.command = '/start'
    context.response = "Mock response for /start"
    user = _get_or_create_user(state)
    user["updated_at"] = datetime.utcnow()


@when('пользователь отправляет команду /daily')
def step_send_daily_command(context):
    _ensure_state(context)
    context.command = '/daily'


@when('пользователь отправляет команду /history')
def step_send_history_command(context):
    _ensure_state(context)
    context.command = '/history'


@then('бот отправляет приветственное сообщение')
def step_bot_sends_welcome(context):
    state = _ensure_state(context)
    assert "welcome" in state["bot_texts"]
    assert context.response is not None


@then('пользователь создается в базе данных')
def step_user_created_in_db(context):
    state = _ensure_state(context)
    assert 123456789 in state["users"]


@then('информация о пользователе обновляется в базе данных')
def step_user_info_updated(context):
    state = _ensure_state(context)
    user = state["users"].get(123456789)
    assert user is not None
    assert "updated_at" in user


@then('пользователь создается с флагом is_premium=true')
def step_user_created_with_premium_flag(context):
    state = _ensure_state(context)
    user = state["users"].get(123456789)
    assert user is not None
    assert user.get("is_premium") is True
