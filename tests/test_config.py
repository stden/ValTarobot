"""
Configuration and utilities for testing.
"""

import os
import sys
from unittest.mock import MagicMock

# Set up the environment for tests
os.environ['ENVIRONMENT'] = 'test'
os.environ['AWS_REGION'] = 'eu-north-1'
os.environ['AWS_ACCESS_KEY_ID'] = 'test'
os.environ['AWS_SECRET_ACCESS_KEY'] = 'test'
os.environ['TABLE_PREFIX'] = 'Test-'
os.environ['DATABASE_URL'] = 'postgresql://tarobot:BC3dEDw1JQKXycaU84YD@localhost:5432/tarobot'
os.environ['DATABASE_TYPE'] = 'postgresql'
os.environ['USE_POSTGRESQL'] = 'True'

def get_test_client():
    """
    Returns a test client for the API, choosing the correct import.
    """
    try:
        from fastapi.testclient import TestClient

        from fastapi_app import app
        return TestClient(app)
    except ImportError:
        try:
            from fastapi.testclient import TestClient
            from main_web import app
            return TestClient(app)
        except ImportError:
            try:
                from app import app
                app.testing = True
                return app.test_client()
            except ImportError:
                # Return a mock if nothing is found
                return MagicMock()

def ensure_test_environment():
    """
    Ensures that the test environment is set up correctly.
    """
    # Add the project root directory to sys.path
    tests_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(tests_dir)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    # Import mock AWS setup
    try:
        import scripts.mock_aws_setup  # noqa: F401
    except ImportError:
        pass

    # Return True to indicate successful initialization
    return True
