
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script to add missing text entries for the Celtic Cross layout and card formats.
"""

import logging
from lambda_package.dynamo_models import BotTextModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Texts to add
MISSING_TEXTS = {
    # Celtic Cross texts
    "celtic_cross_header": "✝️ *Кельтский крест*\nГлубокий расклад, раскрывающий разные аспекты вашей ситуации:",
    "celtic_cross_note": "Внимательно изучите значения карт в каждой позиции:",
    "celtic_cross_footer": "🔮 Этот расклад даёт полную картину вашей ситуации. Обратите внимание на взаимосвязи между картами.",
    
    # Card format texts
    "card_position_format": "📍 *{position}*: {name} ({orientation})\n",
    
    # Card orientation texts
    "upright": "⬆️ Прямое положение",
    "reversed": "🔄 Перевёрнутое положение",
}

def add_texts():
    """Add or update missing texts."""
    added = 0
    updated = 0
    errors = 0
    
    # Get existing keys
    existing_keys = set()
    try:
        for text in BotTextModel.scan():
            existing_keys.add(text.key)
        logger.info(f"Found {len(existing_keys)} existing texts")
    except Exception as e:
        logger.error(f"Error getting existing texts: {e}")
        return
    
    # Add missing texts
    for key, value in MISSING_TEXTS.items():
        try:
            if key in existing_keys:
                # Update existing text
                text = BotTextModel.get(key)
                text.text = value
                text.save()
                updated += 1
                logger.info(f"Updated text: {key}")
            else:
                # Add new text
                text = BotTextModel(
                    key=key,
                    text=value,
                    description=f"Added for Celtic Cross layout ({key})"
                )
                text.save()
                added += 1
                logger.info(f"Added text: {key}")
        except Exception as e:
            errors += 1
            logger.error(f"Error processing text {key}: {e}")
    
    logger.info(f"Results: added {added}, updated {updated}, errors {errors}")

if __name__ == "__main__":
    logger.info("Starting script to add missing Celtic Cross texts")
    add_texts()
    logger.info("Script finished")
