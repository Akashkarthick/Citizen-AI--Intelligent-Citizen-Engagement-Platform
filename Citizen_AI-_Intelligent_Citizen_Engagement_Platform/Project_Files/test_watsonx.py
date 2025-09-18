# test_watsonx.py - Test Watsonx connection
from watsonx_service import WatsonxService

def test_watsonx():
    print("Testing Watsonx connection...")
    
    watsonx = WatsonxService()
    
    # Test connection
    success, message = watsonx.test_connection()
    print(f"Connection test: {'Success' if success else 'Failed'}")
    print(f"Message: {message}")
    
    if success:
        # Test a simple prompt
        prompt = "What is the process for voter ID registration in India?"
        response, error = watsonx.generate_response(prompt)
        
        if response:
            print("\nResponse received:")
            print(response)
        else:
            print(f"\nError: {error}")
    else:
        print("\nCannot test response generation without successful connection.")

if __name__ == "__main__":
    test_watsonx()