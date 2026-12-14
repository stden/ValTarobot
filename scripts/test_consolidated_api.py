"""
Test script for the consolidated API.
This script tests the basic functionality of the consolidated API.
"""
import requests
import sys
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# API base URL
BASE_URL = "http://localhost:5000"

def test_health_endpoint():
    """Test the health endpoint."""
    logger.info("Testing health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            logger.info("Health endpoint test passed")
            return True
        else:
            logger.error(f"Health endpoint test failed with status code {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error testing health endpoint: {e}")
        return False

def test_bot_texts_endpoint():
    """Test the bot texts endpoint."""
    logger.info("Testing bot texts endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/api/bot-texts")
        if response.status_code == 200:
            logger.info("Bot texts endpoint test passed")
            return True
        else:
            logger.error(f"Bot texts endpoint test failed with status code {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error testing bot texts endpoint: {e}")
        return False

def test_cards_endpoint():
    """Test the cards endpoint."""
    logger.info("Testing cards endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/api/cards")
        if response.status_code == 200:
            logger.info("Cards endpoint test passed")
            return True
        else:
            logger.error(f"Cards endpoint test failed with status code {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error testing cards endpoint: {e}")
        return False

def test_random_card_endpoint():
    """Test the random card endpoint."""
    logger.info("Testing random card endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/api/card/random")
        if response.status_code == 200:
            logger.info("Random card endpoint test passed")
            return True
        else:
            logger.error(f"Random card endpoint test failed with status code {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error testing random card endpoint: {e}")
        return False

def test_buttons_endpoint():
    """Test the buttons endpoint."""
    logger.info("Testing buttons endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/api/buttons")
        if response.status_code == 200:
            logger.info("Buttons endpoint test passed")
            return True
        else:
            logger.error(f"Buttons endpoint test failed with status code {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error testing buttons endpoint: {e}")
        return False

def test_root_endpoint():
    """Test the root endpoint."""
    logger.info("Testing root endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            logger.info("Root endpoint test passed")
            return True
        else:
            logger.error(f"Root endpoint test failed with status code {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error testing root endpoint: {e}")
        return False

def run_tests():
    """Run all tests."""
    logger.info("Starting tests...")
    
    # Run tests
    health_test = test_health_endpoint()
    bot_texts_test = test_bot_texts_endpoint()
    cards_test = test_cards_endpoint()
    random_card_test = test_random_card_endpoint()
    buttons_test = test_buttons_endpoint()
    root_test = test_root_endpoint()
    
    # Calculate results
    total_tests = 6
    passed_tests = sum([health_test, bot_texts_test, cards_test, random_card_test, buttons_test, root_test])
    
    # Print summary
    logger.info(f"Tests completed: {passed_tests}/{total_tests} passed")
    
    if passed_tests == total_tests:
        logger.info("All tests passed!")
        return True
    else:
        logger.warning("Some tests failed")
        return False

if __name__ == "__main__":
    logger.info("Test script for the consolidated API")
    logger.info("Make sure the API is running at http://localhost:5000")
    
    success = run_tests()
    sys.exit(0 if success else 1)