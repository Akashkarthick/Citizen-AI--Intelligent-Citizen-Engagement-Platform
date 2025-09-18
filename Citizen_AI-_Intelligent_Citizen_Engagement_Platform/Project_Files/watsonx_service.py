# watsonx_service.py - IBM Watsonx AI Service Integration
import requests
import os
import json
from dotenv import load_dotenv

load_dotenv()

class WatsonxService:
    def __init__(self):
        self.url = os.getenv("WATSONX_URL")
        self.apikey = os.getenv("WATSONX_APIKEY")
        self.project_id = os.getenv("WATSONX_PROJECT_ID")
        self.model_id = os.getenv("WATSONX_MODEL_ID")
        self.is_configured = all([self.url, self.apikey, self.project_id, self.model_id])
    
    def generate_response(self, prompt):
        """Generate response using IBM Watsonx LLM"""
        if not self.is_configured:
            return None, "Watsonx not configured properly"
        
        try:
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.apikey}'
            }
            
            data = {
                "model_id": self.model_id,
                "input": prompt,
                "parameters": {
                    "decoding_method": "greedy",
                    "max_new_tokens": 500,
                    "temperature": 0.7,
                    "repetition_penalty": 1.0
                },
                "project_id": self.project_id
            }
            
            response = requests.post(
                f"{self.url}/ml/v1/text/generation",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                generated_text = result.get('results', [{}])[0].get('generated_text', '').strip()
                return generated_text, None
            else:
                error_msg = f"API error: {response.status_code} - {response.text}"
                return None, error_msg
                
        except Exception as e:
            return None, f"Error: {str(e)}"
    
    def test_connection(self):
        """Test connection to Watsonx service"""
        if not self.is_configured:
            return False, "Missing configuration"
        
        try:
            headers = {
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.apikey}'
            }
            
            response = requests.get(
                f"{self.url}/ml/v1/models",
                headers=headers,
                timeout=10
            )
            
            return response.status_code == 200, f"Status: {response.status_code}"
            
        except Exception as e:
            return False, f"Connection failed: {str(e)}"