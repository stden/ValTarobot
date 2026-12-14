import os
import re
import sys

def find_references(scripts_list, search_dir='.'):
    """
    Find references to the moved scripts in other files.
    
    Args:
        scripts_list: List of script names to search for
        search_dir: Directory to search in
        
    Returns:
        Dictionary mapping file paths to lists of references found
    """
    references = {}
    
    # Create a regex pattern to match imports or subprocess calls to the scripts
    # This will match patterns like:
    # - import script_name
    # - from script_name import ...
    # - subprocess.run(["python", "script_name.py", ...])
    # - os.system("python script_name.py ...")
    # - exec(open("script_name.py").read())
    
    # Create a pattern for each script name
    patterns = []
    for script in scripts_list:
        script_name = os.path.splitext(script)[0]  # Remove .py extension
        patterns.append(re.compile(r'import\s+' + re.escape(script_name) + r'\b'))
        patterns.append(re.compile(r'from\s+' + re.escape(script_name) + r'\s+import'))
        patterns.append(re.compile(r'["\']python\s+' + re.escape(script) + r'\b'))
        patterns.append(re.compile(r'["\']' + re.escape(script) + r'["\']'))
    
    # Walk through all files in the directory
    for root, dirs, files in os.walk(search_dir):
        # Skip the scripts directory itself and any version control directories
        if '.git' in dirs:
            dirs.remove('.git')
        if 'scripts' in dirs:
            dirs.remove('scripts')
        if 'venv' in dirs:
            dirs.remove('venv')
        if 'node_modules' in dirs:
            dirs.remove('node_modules')
            
        for file in files:
            # Only check Python files, shell scripts, and batch files
            if file.endswith(('.py', '.sh', '.cmd', '.bat')):
                file_path = os.path.join(root, file)
                
                # Skip the find_script_references.py and move_scripts.py files
                if file in ['find_script_references.py', 'move_scripts.py']:
                    continue
                    
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        
                    # Check for matches with each pattern
                    file_references = []
                    for pattern in patterns:
                        matches = pattern.findall(content)
                        if matches:
                            file_references.append((pattern.pattern, matches))
                    
                    if file_references:
                        references[file_path] = file_references
                except Exception as e:
                    print(f"Error reading {file_path}: {str(e)}")
    
    return references

def main():
    """
    Main function to find references to moved scripts.
    """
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
    
    print("Searching for references to moved scripts...")
    references = find_references(moved_scripts)
    
    if not references:
        print("No references found.")
        return
    
    print(f"Found references in {len(references)} files:")
    for file_path, file_references in references.items():
        print(f"\n{file_path}:")
        for pattern, matches in file_references:
            print(f"  - Pattern: {pattern}")
            print(f"    Matches: {matches}")
    
    print("\nYou may need to update these references to point to the scripts in the scripts directory.")

if __name__ == "__main__":
    main()