import os
import re


def update_references(file_path, scripts_list):
    """
    Update references to moved scripts in a file.

    Args:
        file_path: Path to the file to update
        scripts_list: List of script names that were moved

    Returns:
        bool: True if the file was updated, False otherwise
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        original_content = content

        # Update import statements
        for script in scripts_list:
            script_name = os.path.splitext(script)[0]  # Remove .py extension

            # Update "import script_name" to "import scripts.script_name"
            content = re.sub(r"import\s+" + re.escape(script_name) + r"\b", f"import scripts.{script_name}", content)

            # Update "from script_name import" to "from scripts.script_name import"
            content = re.sub(
                r"from\s+" + re.escape(script_name) + r"\s+import", f"from scripts.{script_name} import", content
            )

            # Update references to script files in strings
            content = re.sub(r'(["\'])' + re.escape(script) + r'(["\'])', f"\\1scripts/{script}\\2", content)

        # Check if the content was modified
        if content != original_content:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            return True

        return False
    except Exception as e:
        print(f"Error updating {file_path}: {str(e)}")
        return False


def main():
    """
    Main function to update references to moved scripts.
    """
    # List of files to update (from find_script_references.py output)
    files_to_update = [
        "./bot.py",
        "./consolidated_api.py",
        "./dynamo_handlers.py",
        "./dynamo_tarot_data.py",
        "./fastapi_app.py",
        "./handlers.py",
        "./main.py",
        "./main_web.py",
        "./services/openai_service.py",
        "./tests/conftest_root.py",
        "./tests/test_advanced_layouts.py",
        "./tests/test_bot_run_polling.py",
        "./tests/test_complex_reading.py",
        "./tests/test_complex_reading_handler.py",
        "./tests/test_config.py",
        "./tests/test_conversation_handlers.py",
    ]

    # List of scripts that were moved
    moved_scripts = [
        "add_advanced_layout_texts.py",
        "add_celtic_texts.py",
        "add_cmd_advanced_text.py",
        "add_complex_command.py",
        "add_help_text.py",
        "add_missing_bot_texts.py",
        "add_missing_layout_texts.py",
        "add_missing_tarot_texts.py",
        "add_missing_texts_for_demo.py",
        "add_missing_translations.py",
        "admin_lambda.py",
        "advanced_layouts.py",
        "advanced_layouts_new.py",
        "analytics_api.py",
        "aws_setup.py",
        "build_mini_app.py",
        "check_aws_auth.py",
        "check_aws_connection.py",
        "check_cards.py",
        "check_dynamodb_migration.py",
        "check_dynamodb_tables.py",
        "check_help_text.py",
        "check_tables.py",
        "complex_reading_handler.py",
        "create_bot_texts_table.py",
        "create_missing_tables.py",
        "create_test_data.py",
        "direct_add_missing_texts.py",
        "direct_dynamo_update.py",
        "dump_dynamodb.py",
        "find_aws_account_id_usage.py",
        "fix_tarot_cards.py",
        "generate_missing_texts.py",
        "gpt_handler.py",
        "initialize_tarot_cards.py",
        "initialize_tarot_cards_batch.py",
        "init_dynamodb.py",
        "init_dynamodb_data.py",
        "init_tables_pynamodb.py",
        "mock_aws_setup.py",
        "mock_stripe.py",
        "restore_dynamodb.py",
        "run_bot.py",
        "run_server.py",
        "run_tests.py",
        "run_web.py",
        "run_with_uvicorn_worker.py",
        "runweb_cmd.py",
        "setup_dynamodb_local.py",
        "setup_webhook.py",
        "simple_add_missing_texts.py",
        "start_app.py",
        "start_bot.py",
        "start_fastapi.py",
        "stripe_handler.py",
        "stripe_payment_api.py",
        "test_consolidated_api.py",
        "test_svelte_page.py",
    ]

    print("Updating references to moved scripts...")
    updated_count = 0

    for file_path in files_to_update:
        # Normalize path
        file_path = os.path.normpath(file_path)

        # Check if file exists
        if not os.path.exists(file_path):
            print(f"Skipping {file_path}: File not found")
            continue

        # Update references in the file
        if update_references(file_path, moved_scripts):
            print(f"Updated references in {file_path}")
            updated_count += 1
        else:
            print(f"No changes needed in {file_path}")

    print(f"\nSummary: Updated {updated_count} files")

    # Create an __init__.py file in the scripts directory if it doesn't exist
    scripts_init_path = os.path.join("scripts", "__init__.py")
    if not os.path.exists(scripts_init_path):
        try:
            with open(scripts_init_path, "w", encoding="utf-8") as f:
                f.write('"""Scripts package for auxiliary Python scripts."""\n')
            print(f"Created {scripts_init_path}")
        except Exception as e:
            print(f"Error creating {scripts_init_path}: {str(e)}")

    print("\nDon't forget to test the application to ensure everything still works correctly.")


if __name__ == "__main__":
    main()
