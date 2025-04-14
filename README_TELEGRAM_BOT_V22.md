# Python-Telegram-Bot Version 22 Migration Guide

## Overview

This document provides information about migrating from python-telegram-bot version 20.x to version 22.x in the ValTarobot project.

## Changes Made

### Requirements Files Updated

The following requirements files were updated to use python-telegram-bot version 22:

- `requirements-lightsail.txt`: Updated from `>=20.0,<21.0` to `>=22.0,<23.0`
- `requirements-lambda.txt`: Updated from `>=20.0,<21.0` to `>=22.0,<23.0`
- `requirements-eb.txt`: Updated from `>=20.4` to `>=22.0`
- `requirements-admin-lambda.txt`: Already specified version 22.0

### Import Changes

In python-telegram-bot version 22, the `Chat` class has been moved from the `telegram` module to `telegram._chat`. The following files were updated to reflect this change:

- `tests/test_e2e_bot.py`
- `tests/test_e2e_message_logging.py`
- `tests/test_advanced_layouts.py`
- `tests/test_complex_reading.py`
- `tests/test_complex_reading_handler.py`

The import statements were changed from:

```python
from telegram import Chat, ...
```

to:

```python
from telegram import ...
from telegram._chat import Chat
```

## Potential Issues

When upgrading to python-telegram-bot version 22, be aware of the following potential issues:

1. Other classes might have been moved to different modules as well
2. API changes might require updates to the code beyond import statements
3. The library's behavior might have changed in subtle ways

## Testing

After making these changes, it's recommended to:

1. Run the test suite to ensure everything works as expected
2. Test the bot manually to verify its functionality
3. Monitor the bot's behavior in production for any unexpected issues

## References

- [Python-Telegram-Bot Documentation](https://python-telegram-bot.readthedocs.io/)
- [Python-Telegram-Bot GitHub Repository](https://github.com/python-telegram-bot/python-telegram-bot)