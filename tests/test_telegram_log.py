import logging
import os

from logging_utils import log_tg

# Setup logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def main():
    """Test the telegram_send_message function."""
    logger.info("Testing telegram_send_message function")

    # Check if TELEGRAM_BOT_LOG is set
    if not os.environ.get('TELEGRAM_BOT_LOG'):
        logger.error("TELEGRAM_BOT_LOG environment variable not set")
        logger.info("Please set the TELEGRAM_BOT_LOG environment variable and try again")
        return

    # Send a test message
    test_message = "<b>Test Error Message</b>\nThis is a test of the telegram_send_message function."
    log_tg(test_message)

    logger.info("Test completed")


if __name__ == "__main__":
    main()
