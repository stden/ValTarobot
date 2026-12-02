import requests
import os
import sys

def test_svelte_page():
    """
    Test that the Svelte page is correctly served from the root.
    """
    print("Testing that the Svelte page is correctly served from the root...")
    
    # Make a request to the root endpoint
    try:
        response = requests.get("http://localhost:5000/")
        
        # Check that the response is successful
        if response.status_code == 200:
            print("✅ Successfully received a response from the server")
        else:
            print(f"❌ Received a {response.status_code} response from the server")
            return False
        
        # Check that the response contains Svelte-specific content
        if "Tarot Bot Svelte App" in response.text:
            print("✅ Response contains Svelte app title")
        else:
            print("❌ Response does not contain Svelte app title")
            return False
        
        # Check that the response does not contain the admin panel content
        if "Панель управления Тароботом" not in response.text:
            print("✅ Response does not contain admin panel content")
        else:
            print("❌ Response contains admin panel content")
            return False
        
        print("✅ All tests passed! The Svelte page is correctly served from the root.")
        return True
    
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to the server. Make sure the FastAPI application is running.")
        return False
    except Exception as e:
        print(f"❌ An error occurred: {e}")
        return False

if __name__ == "__main__":
    # Check if the server is running
    print("Note: This test assumes the FastAPI application is running on http://localhost:5000/")
    print("If it's running on a different URL, please update the script.")
    
    # Run the test
    success = test_svelte_page()
    
    # Exit with appropriate status code
    sys.exit(0 if success else 1)