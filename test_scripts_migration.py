import os
import sys
import importlib
import subprocess
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_file_existence():
    """
    Test that the scripts exist in the scripts directory.
    """
    logger.info("Testing file existence in scripts directory...")

    # List of scripts to check
    scripts_to_check = [
        "advanced_layouts.py",
        "complex_reading_handler.py",
        "gpt_handler.py",
        "run_bot.py",
        "mock_aws_setup.py",
    ]

    success_count = 0
    failure_count = 0

    for script_name in scripts_to_check:
        script_path = os.path.join("scripts", script_name)
        if os.path.exists(script_path):
            logger.info(f"Script exists: {script_path}")
            success_count += 1
        else:
            logger.error(f"Script not found: {script_path}")
            failure_count += 1

    logger.info(f"File existence tests: {success_count} succeeded, {failure_count} failed")
    return success_count, failure_count

def test_file_references():
    """
    Test that file references to scripts have been updated correctly.
    """
    logger.info("Testing file references to scripts...")

    # Files to check for updated references
    files_to_check = [
        "bot.py",
        "dynamo_tarot_data.py",
    ]

    success_count = 0
    failure_count = 0

    for file_path in files_to_check:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check for references to scripts directory
            if "scripts/" in content:
                logger.info(f"Found updated references in {file_path}")
                success_count += 1
            else:
                logger.error(f"No updated references found in {file_path}")
                failure_count += 1
        except Exception as e:
            logger.error(f"Error checking {file_path}: {e}")
            failure_count += 1

    logger.info(f"File reference tests: {success_count} succeeded, {failure_count} failed")
    return success_count, failure_count

def test_init_file():
    """
    Test that the __init__.py file exists in the scripts directory.
    """
    logger.info("Testing __init__.py file in scripts directory...")

    init_path = os.path.join("scripts", "__init__.py")

    if os.path.exists(init_path):
        logger.info(f"__init__.py file exists: {init_path}")
        return True
    else:
        logger.error(f"__init__.py file not found: {init_path}")
        return False

def main():
    """
    Main function to run all tests.
    """
    logger.info("Starting tests for scripts migration...")

    # Test file existence
    file_success, file_failure = test_file_existence()

    # Test file references
    ref_success, ref_failure = test_file_references()

    # Test init file
    init_success = test_init_file()

    # Print summary
    logger.info("\nTest Summary:")
    logger.info(f"File existence tests: {file_success} succeeded, {file_failure} failed")
    logger.info(f"File reference tests: {ref_success} succeeded, {ref_failure} failed")
    logger.info(f"Init file test: {'Succeeded' if init_success else 'Failed'}")

    # Determine overall success
    overall_success = (file_failure == 0 and ref_failure == 0 and init_success)

    if overall_success:
        logger.info("\nAll tests passed! The scripts migration was successful.")
        return 0
    else:
        logger.error("\nSome tests failed. The scripts migration may need additional fixes.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
