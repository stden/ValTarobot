import logging

import pytest
from moto import dynamodb  # вместо mock_dynamodb2

from dynamo_buttons import (
    create_button,
    get_all_buttons,
    get_buttons_by_category,
    get_visible_buttons,
    populate_buttons,
    update_button,
)
from dynamo_models import ButtonModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@pytest.fixture(autouse=True)
def dynamo_mock():
    with dynamodb.mock_dynamodb():
        # создаём таблицу в «in-memory» moto
        ButtonModel.create_table(
            read_capacity_units=1,
            write_capacity_units=1,
            wait=True
        )
        yield
        # после выхода из контекста таблица «упадёт»


def test_populate_and_get_buttons():
    assert populate_buttons() is True
    all_buttons = get_all_buttons()
    assert len(all_buttons) > 0
    visible = get_visible_buttons()
    assert all(btn.is_visible for btn in visible)
    main = get_buttons_by_category("main_menu")
    assert isinstance(main, list)


def test_update_visibility():
    populate_buttons()
    btn = ButtonModel.get("daily_button")
    original = btn.is_visible
    update_button("daily_button", is_visible=not original)
    btn2 = ButtonModel.get("daily_button")
    assert btn2.is_visible != original
    update_button("daily_button", is_visible=original)
    btn3 = ButtonModel.get("daily_button")
    assert btn3.is_visible == original


def test_create_button_with_visibility():
    result = create_button(
        button_id="test_visibility_button",
        text="Test",
        category="test",
        description="For testing",
        is_visible=False
    )
    assert result is True
    btn = ButtonModel.get("test_visibility_button")
    assert btn.is_visible is False
    btn.delete()
