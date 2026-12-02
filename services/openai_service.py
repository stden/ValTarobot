"""
Service for OpenAI interactions.
This service handles all operations related to OpenAI, including:
- Enhancing card meanings
- Generating interpretations for readings
"""
import logging
import os
from typing import Optional, Dict, Any, List

# Setup logging
logger = logging.getLogger(__name__)

def enhance_card_meaning(card_name: str, is_reversed: bool, basic_meaning: str) -> str:
    """
    Enhance a card meaning using OpenAI.
    
    Args:
        card_name: The name of the card
        is_reversed: Whether the card is reversed
        basic_meaning: The basic meaning of the card
        
    Returns:
        str: The enhanced meaning of the card
    """
    try:
        # Import here to avoid circular imports
        from scripts.gpt_handler import enhance_card_meaning as gpt_enhance_card_meaning
        
        # Get the enhanced meaning from OpenAI
        enhanced_meaning = gpt_enhance_card_meaning(card_name, is_reversed, basic_meaning)
        
        return enhanced_meaning
    except Exception as e:
        logger.error(f"Error enhancing card meaning for {card_name}: {e}")
        # In case of error, return the basic meaning
        return basic_meaning

def generate_reading_interpretation(
    cards: List[Dict[str, Any]], 
    layout_type: str, 
    question: Optional[str] = None
) -> str:
    """
    Generate an interpretation for a reading using OpenAI.
    
    Args:
        cards: A list of cards in the reading, each with position and orientation
        layout_type: The type of layout (single, three, celtic)
        question: The question asked by the user (optional)
        
    Returns:
        str: The interpretation of the reading
    """
    try:
        # Import here to avoid circular imports
        from scripts.gpt_handler import interpret_tarot_reading
        
        # Convert card data to the format expected by interpret_tarot_reading
        cards_info = []
        for card in cards:
            cards_info.append({
                'name': card.get('name', 'Unknown card'),
                'position': card.get('position', 'Unknown position'),
                'reversed': card.get('is_reversed', False)
            })
        
        # Get the interpretation from OpenAI
        interpretation = interpret_tarot_reading(cards_info, question)
        
        return interpretation
    except Exception as e:
        logger.error(f"Error generating reading interpretation: {e}")
        # In case of error, generate a simple interpretation
        return generate_simple_interpretation(cards, layout_type)

def generate_simple_interpretation(cards: List[Dict[str, Any]], layout_type: str) -> str:
    """
    Generate a simple interpretation for a reading without using OpenAI.
    
    Args:
        cards: A list of cards in the reading, each with position and orientation
        layout_type: The type of layout (single, three, celtic)
        
    Returns:
        str: A simple interpretation of the reading
    """
    interpretation = "Интерпретация расклада:\n\n"
    
    for card in cards:
        card_name = card.get('name', 'Неизвестная карта')
        position = card.get('position', 'Неизвестная позиция').capitalize()
        is_reversed = card.get('is_reversed', False)
        
        orientation = "перевернутом положении" if is_reversed else "прямом положении"
        meaning = card.get('reversed_meaning' if is_reversed else 'upright_meaning', 
                          'Значение не найдено')
        
        interpretation += f"Карта в позиции {position}: {card_name} ({orientation})\n"
        interpretation += f"{meaning}\n\n"
    
    return interpretation