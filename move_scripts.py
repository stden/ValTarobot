import os
import shutil
import sys

def move_scripts_to_directory():
    """
    Move auxiliary Python scripts from the root directory to the scripts directory.
    """
    # List of auxiliary scripts to move
    auxiliary_scripts = [
        # add_* scripts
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
        
        # admin scripts
        "admin_lambda.py",
        
        # advanced layouts scripts
        "advanced_layouts.py",
        "advanced_layouts_new.py",
        
        # analytics scripts
        "analytics_api.py",
        
        # aws scripts
        "aws_setup.py",
        
        # build scripts
        "build_mini_app.py",
        
        # check_* scripts
        "check_aws_auth.py",
        "check_aws_connection.py",
        "check_cards.py",
        "check_dynamodb_migration.py",
        "check_dynamodb_tables.py",
        "check_help_text.py",
        "check_tables.py",
        
        # complex reading scripts
        "complex_reading_handler.py",
        
        # create_* scripts
        "create_bot_texts_table.py",
        "create_missing_tables.py",
        "create_test_data.py",
        
        # direct_* scripts
        "direct_add_missing_texts.py",
        "direct_dynamo_update.py",
        
        # dump scripts
        "dump_dynamodb.py",
        
        # find scripts
        "find_aws_account_id_usage.py",
        
        # fix scripts
        "fix_tarot_cards.py",
        
        # generate scripts
        "generate_missing_texts.py",
        
        # gpt scripts
        "gpt_handler.py",
        
        # initialize scripts
        "initialize_tarot_cards.py",
        "initialize_tarot_cards_batch.py",
        
        # init scripts
        "init_dynamodb.py",
        "init_dynamodb_data.py",
        "init_tables_pynamodb.py",
        
        # mock scripts
        "mock_aws_setup.py",
        "mock_stripe.py",
        
        # restore scripts
        "restore_dynamodb.py",
        
        # run scripts
        "run_bot.py",
        "run_server.py",
        "run_tests.py",
        "run_web.py",
        "run_with_uvicorn_worker.py",
        "runweb_cmd.py",
        
        # setup scripts
        "setup_dynamodb_local.py",
        "setup_webhook.py",
        
        # simple scripts
        "simple_add_missing_texts.py",
        
        # start scripts
        "start_app.py",
        "start_bot.py",
        "start_fastapi.py",
        
        # stripe scripts
        "stripe_handler.py",
        "stripe_payment_api.py",
        
        # test scripts
        "test_consolidated_api.py",
        "test_svelte_page.py",
    ]
    
    # Ensure scripts directory exists
    scripts_dir = "scripts"
    if not os.path.exists(scripts_dir):
        os.makedirs(scripts_dir)
        print(f"Created directory: {scripts_dir}")
    
    # Move each script
    moved_count = 0
    skipped_count = 0
    error_count = 0
    
    for script in auxiliary_scripts:
        source_path = script
        dest_path = os.path.join(scripts_dir, script)
        
        # Check if source file exists
        if not os.path.exists(source_path):
            print(f"Skipping {script}: File not found")
            skipped_count += 1
            continue
        
        # Check if destination file already exists
        if os.path.exists(dest_path):
            print(f"Skipping {script}: Already exists in scripts directory")
            skipped_count += 1
            continue
        
        try:
            # Move the file
            shutil.move(source_path, dest_path)
            print(f"Moved {script} to {scripts_dir}/")
            moved_count += 1
        except Exception as e:
            print(f"Error moving {script}: {str(e)}")
            error_count += 1
    
    # Print summary
    print(f"\nSummary:")
    print(f"  - {moved_count} scripts moved")
    print(f"  - {skipped_count} scripts skipped")
    print(f"  - {error_count} errors encountered")
    
    return moved_count, skipped_count, error_count

if __name__ == "__main__":
    print("Moving auxiliary Python scripts to scripts directory...")
    moved, skipped, errors = move_scripts_to_directory()
    
    if errors > 0:
        print("Completed with errors.")
        sys.exit(1)
    else:
        print("Completed successfully.")
        sys.exit(0)