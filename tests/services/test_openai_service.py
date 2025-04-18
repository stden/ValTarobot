"""
Unit tests for the openai_service module.
"""
import pytest
from unittest.mock import patch, MagicMock

from services.openai_service import (
    enhance_card_meaning,
    generate_reading_interpretation,
    generate_simple_interpretation
)

# Sample card data for testing
SAMPLE_CARD = {
    'id': 1,
    'name': 'The Fool',
    'description': 'The Fool represents new beginnings, faith in the future, and innocence.',
    'upright_meaning': 'Beginnings, innocence, spontaneity, a free spirit',
    'reversed_meaning': 'Holding back, recklessness, risk-taking',
    'image_url': 'https://example.com/fool.jpg'
}

# Sample cards for testing
SAMPLE_CARDS = [
    {
        'card_id': 1,
        'name': 'The Fool',
        'position': 'past',
        'is_reversed': False,
        'upright_meaning': 'Beginnings, innocence, spontaneity, a free spirit',
        'reversed_meaning': 'Holding back, recklessness, risk-taking'
    },
    {
        'card_id': 2,
        'name': 'The Magician',
        'position': 'present',
        'is_reversed': True,
        'upright_meaning': 'Manifestation, resourcefulness, power, inspired action',
        'reversed_meaning': 'Manipulation, poor planning, untapped talents'
    },
    {
        'card_id': 3,
        'name': 'The High Priestess',
        'position': 'future',
        'is_reversed': False,
        'upright_meaning': 'Intuition, sacred knowledge, divine feminine, the subconscious mind',
        'reversed_meaning': 'Secrets, disconnected from intuition, withdrawal and silence'
    }
]

def test_enhance_card_meaning():
    """Test the enhance_card_meaning function."""
    # Mock the gpt_handler.enhance_card_meaning function
    with patch('services.openai_service.gpt_enhance_card_meaning') as mock_enhance:
        # Set up the mock to return an enhanced meaning
        enhanced_meaning = "This is an enhanced meaning for The Fool card."
        mock_enhance.return_value = enhanced_meaning
        
        # Call the function
        result = enhance_card_meaning(
            card_name="The Fool",
            is_reversed=False,
            basic_meaning=SAMPLE_CARD['upright_meaning']
        )
        
        # Check that the mock was called with the correct arguments
        mock_enhance.assert_called_once_with(
            "The Fool",
            False,
            SAMPLE_CARD['upright_meaning']
        )
        
        # Check the returned value
        assert result == enhanced_meaning

def test_enhance_card_meaning_error():
    """Test the enhance_card_meaning function when an error occurs."""
    # Mock the gpt_handler.enhance_card_meaning function to raise an exception
    with patch('services.openai_service.gpt_enhance_card_meaning') as mock_enhance:
        mock_enhance.side_effect = Exception("OpenAI API error")
        
        # Call the function
        result = enhance_card_meaning(
            card_name="The Fool",
            is_reversed=False,
            basic_meaning=SAMPLE_CARD['upright_meaning']
        )
        
        # Check that the mock was called with the correct arguments
        mock_enhance.assert_called_once_with(
            "The Fool",
            False,
            SAMPLE_CARD['upright_meaning']
        )
        
        # Check that the basic meaning was returned
        assert result == SAMPLE_CARD['upright_meaning']

def test_generate_reading_interpretation():
    """Test the generate_reading_interpretation function."""
    # Mock the gpt_handler.generate_reading_interpretation function
    with patch('services.openai_service.gpt_generate_reading_interpretation') as mock_generate:
        # Set up the mock to return an interpretation
        interpretation = "This is an interpretation of the reading."
        mock_generate.return_value = interpretation
        
        # Call the function
        result = generate_reading_interpretation(
            cards=SAMPLE_CARDS,
            layout_type="three",
            question="What does my future hold?"
        )
        
        # Check that the mock was called with the correct arguments
        mock_generate.assert_called_once_with(
            SAMPLE_CARDS,
            "three",
            "What does my future hold?"
        )
        
        # Check the returned value
        assert result == interpretation

def test_generate_reading_interpretation_error():
    """Test the generate_reading_interpretation function when an error occurs."""
    # Mock the gpt_handler.generate_reading_interpretation function to raise an exception
    with patch('services.openai_service.gpt_generate_reading_interpretation') as mock_generate:
        mock_generate.side_effect = Exception("OpenAI API error")
        
        # Mock the generate_simple_interpretation function
        with patch('services.openai_service.generate_simple_interpretation') as mock_simple:
            # Set up the mock to return a simple interpretation
            simple_interpretation = "This is a simple interpretation."
            mock_simple.return_value = simple_interpretation
            
            # Call the function
            result = generate_reading_interpretation(
                cards=SAMPLE_CARDS,
                layout_type="three",
                question="What does my future hold?"
            )
            
            # Check that the mocks were called with the correct arguments
            mock_generate.assert_called_once_with(
                SAMPLE_CARDS,
                "three",
                "What does my future hold?"
            )
            mock_simple.assert_called_once_with(SAMPLE_CARDS, "three")
            
            # Check the returned value
            assert result == simple_interpretation

def test_generate_simple_interpretation():
    """Test the generate_simple_interpretation function."""
    # Call the function
    result = generate_simple_interpretation(
        cards=SAMPLE_CARDS,
        layout_type="three"
    )
    
    # Check that the result is a string
    assert isinstance(result, str)
    
    # Check that the result contains the card names and positions
    assert "The Fool" in result
    assert "The Magician" in result
    assert "The High Priestess" in result
    assert "past" in result.lower()
    assert "present" in result.lower()
    assert "future" in result.lower()