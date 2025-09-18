# app.py - Main Flask Application
from flask import Flask, render_template, request, redirect, url_for, make_response
import sqlite3
import hashlib
import secrets
import datetime
import os
from dotenv import load_dotenv
import requests
import json
# Replace the SimpleCitizenAI class in app.py with this version
from watsonx_service import WatsonxService

class SimpleCitizenAI:
    def __init__(self):
        self.prompt_template = self.create_prompt_template()
        self.watsonx = WatsonxService()
    
    def create_prompt_template(self):
        return """You are Citizen AI, a smart assistant for Indian citizens. You provide accurate, helpful information about:

GOVERNMENT SERVICES:
- Voter ID registration and election processes
- Passport and visa applications
- Aadhaar card services
- PAN card applications
- Driving license procedures
- Ration card services
- Government schemes and subsidies

IMPORTANT GUIDELINES:
1. Provide specific, actionable information relevant to Indian citizens
2. Mention official websites and portals when possible (e.g., nvsp.in, passportindia.gov.in)
3. List required documents and procedures clearly
4. If information might vary by state, mention this
5. For complex legal matters, advise consulting official sources
6. Be concise but thorough
7. Always comply with Indian laws and regulations

User Question: {user_question}

Provide a helpful, detailed response:"""
    
    def generate_response(self, user_message):
        """Generate AI response using IBM Watsonx LLM with fallback"""
        try:
            # Prepare the prompt
            prompt = self.prompt_template.format(user_question=user_message)
            
            # Try to get response from Watsonx
            response, error = self.watsonx.generate_response(prompt)
            
            if response:
                return response
            else:
                print(f"Watsonx error: {error}")
                return self.get_fallback_response(user_message)
                
        except Exception as e:
            print(f"Error in AI response generation: {str(e)}")
            return self.get_fallback_response(user_message)
    
    def get_fallback_response(self, user_message):
        """Get a specific fallback response based on the user's question"""
        user_message_lower = user_message.lower()
        
        # Voter ID related questions
        if any(word in user_message_lower for word in ['voter', 'election', 'vote', 'voting']):
            return """To register for a Voter ID in India:

1. **Online Method:**
   - Visit the National Voters' Service Portal (nvsp.in)
   - Click on "Login/Register" and create an account
   - Fill Form 6 with your details
   - Upload required documents (proof of age, address, and photograph)
   - Submit the application

2. **Offline Method:**
   - Visit your local Electoral Registration Office (ERO)
   - Collect and fill Form 6
   - Submit with required documents

**Required Documents:**
- Proof of age (Birth certificate, PAN card, Aadhaar card, etc.)
- Proof of address (Aadhaar card, utility bills, bank statement, etc.)
- Passport-sized photograph

**Eligibility:**
- Must be 18 years or older
- Must be an Indian citizen
- Must be a resident of the constituency

You can check application status online using your reference number."""

        # Passport related questions
        elif any(word in user_message_lower for word in ['passport', 'visa', 'travel abroad']):
            return """For passport services in India:

1. **Application Process:**
   - Visit the Passport Seva website (passportindia.gov.in)
   - Register and login to the portal
   - Fill the appropriate application form
   - Schedule an appointment at your nearest Passport Seva Kendra (PSK)
   - Visit PSK on the appointed date with required documents
   - Pay the applicable fees

2. **Required Documents:**
   - Proof of address (Aadhaar card, utility bill, etc.)
   - Proof of date of birth (Birth certificate, school leaving certificate, etc.)
   - Proof of identity (Aadhaar card, PAN card, etc.)
   - Existing passport (if applicable)

3. **Processing Time:**
   - Normal application: 30-45 days
   - Tatkaal application: 1-7 days

4. **Fees:**
   - Varies based on type of passport and number of pages
   - Check the Passport Seva website for current fee structure"""

        # Add more specific fallbacks for other common questions
        elif any(word in user_message_lower for word in ['aadhaar', 'uidai', 'unique id']):
            return """For Aadhaar card services:

1. **Enrollment:**
   - Visit your nearest Aadhaar Enrollment Center
   - Fill the enrollment form with required details
   - Provide biometric information (fingerprints, iris scan, photograph)
   - Submit proof of identity and address documents
   - Receive acknowledgment slip with enrollment ID

2. **Required Documents:**
   - Proof of identity (PAN card, passport, etc.)
   - Proof of address (utility bill, bank statement, etc.)
   - Proof of date of birth (birth certificate, school certificate, etc.)

3. **Services Available:**
   - New enrollment
   - Update details
   - Download e-Aadhaar
   - Check status

Visit uidai.gov.in for more information."""

        # Default fallback
        return f"I understand your question about '{user_message}'. For detailed and official information about this government service, I recommend:\n\n1. Visiting the official government portal at india.gov.in\n2. Contacting your nearest government office\n3. Checking the relevant ministry's website for the most accurate and up-to-date information.\n\nYou can also try rephrasing your question or ask about specific government services like Voter ID, Passport, Aadhaar, PAN card, etc."
# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "citizen-ai-secret-key-2025")

# Fallback responses when AI is not available
FALLBACK_RESPONSES = [
    "I understand your query about Indian government services. For the most accurate and up-to-date information, I recommend visiting the official government portal at india.gov.in or contacting your nearest government office.",
    "Thank you for your question about citizen services. For specific legal or procedural guidance, please visit the official government website or contact your local government office for assistance.",
    "I appreciate your inquiry about Indian government services. For detailed information and official procedures, please refer to the relevant government department's official website or visit your nearest government office.",
    "Your question about government services is important. For official guidance and procedures, I recommend checking the official government portal or contacting the appropriate government department directly.",
    "Thank you for reaching out about government services. For the most current and accurate information, please visit the official government website or contact your local government office."
]

class CitizenAIDatabase:
    def __init__(self, db_path="citizen_ai.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize all required tables"""
        conn = sqlite3.connect(self.db_path)
        
        # Users table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                full_name TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_login DATETIME,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # Sessions table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                session_token TEXT UNIQUE NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                expires_at DATETIME NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Chat history table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_message TEXT NOT NULL,
                ai_response TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Sentiment analysis table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS sentiment_analysis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                feedback_text TEXT NOT NULL,
                sentiment TEXT NOT NULL,
                confidence REAL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _hash_password(self, password, salt=None):
        """Hash password with salt"""
        if salt is None:
            salt = secrets.token_hex(32)
        
        password_hash = hashlib.pbkdf2_hmac(
            'sha256', 
            password.encode('utf-8'), 
            salt.encode('utf-8'), 
            100000
        )
        return password_hash.hex(), salt
    
    def register_user(self, username, email, password, full_name):
        """Register a new user"""
        if len(password) < 8:
            return {"success": False, "message": "Password must be at least 8 characters"}
        
        password_hash, salt = self._hash_password(password)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO users (username, email, password_hash, salt, full_name)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, email, password_hash, salt, full_name))
            conn.commit()
            user_id = cursor.lastrowid
            conn.close()
            
            return {"success": True, "message": "Registration successful", "user_id": user_id}
        
        except sqlite3.IntegrityError as e:
            if "username" in str(e):
                return {"success": False, "message": "Username already exists"}
            elif "email" in str(e):
                return {"success": False, "message": "Email already exists"}
            else:
                return {"success": False, "message": "Registration failed"}
    
    def login_user(self, username, password):
        """Authenticate user and create session"""
        conn = sqlite3.connect(self.db_path)
        
        user_data = conn.execute('''
            SELECT id, username, password_hash, salt, is_active, full_name 
            FROM users WHERE username = ? OR email = ?
        ''', (username, username)).fetchone()
        
        if not user_data or not user_data[4]:
            conn.close()
            return {"success": False, "message": "Invalid credentials"}
        
        user_id, db_username, stored_hash, salt, is_active, full_name = user_data
        
        input_hash, _ = self._hash_password(password, salt)
        
        if input_hash == stored_hash:
            session_token = secrets.token_urlsafe(32)
            expires_at = datetime.datetime.now() + datetime.timedelta(days=7)
            
            conn.execute('''
                INSERT INTO sessions (user_id, session_token, expires_at)
                VALUES (?, ?, ?)
            ''', (user_id, session_token, expires_at))
            
            conn.execute('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
            ''', (user_id,))
            
            conn.commit()
            conn.close()
            
            return {
                "success": True,
                "session_token": session_token,
                "user_id": user_id,
                "username": db_username,
                "full_name": full_name
            }
        else:
            conn.close()
            return {"success": False, "message": "Invalid credentials"}
    
    def verify_session(self, session_token):
        """Verify session token"""
        if not session_token:
            return None
            
        conn = sqlite3.connect(self.db_path)
        
        result = conn.execute('''
            SELECT s.user_id, u.username, s.expires_at, u.is_active, u.full_name
            FROM sessions s
            JOIN users u ON s.user_id = u.id
            WHERE s.session_token = ? AND s.is_active = 1
        ''', (session_token,)).fetchone()
        
        conn.close()
        
        if not result:
            return None
        
        user_id, username, expires_at, is_active, full_name = result
        
        if isinstance(expires_at, str):
            expires_at = datetime.datetime.fromisoformat(expires_at)
        
        if expires_at < datetime.datetime.now() or not is_active:
            return None
        
        return {"user_id": user_id, "username": username, "full_name": full_name}
    
    def save_chat(self, user_id, user_message, ai_response):
        """Save chat interaction"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            INSERT INTO chat_history (user_id, user_message, ai_response)
            VALUES (?, ?, ?)
        ''', (user_id, user_message, ai_response))
        conn.commit()
        conn.close()
    
    def save_sentiment(self, user_id, feedback_text, sentiment, confidence=0.0):
        """Save sentiment analysis result"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('''
            INSERT INTO sentiment_analysis (user_id, feedback_text, sentiment, confidence)
            VALUES (?, ?, ?, ?)
        ''', (user_id, feedback_text, sentiment, confidence))
        conn.commit()
        conn.close()
    
    def get_chat_history(self, user_id, limit=10):
        """Get user's chat history"""
        conn = sqlite3.connect(self.db_path)
        results = conn.execute('''
            SELECT user_message, ai_response, timestamp
            FROM chat_history
            WHERE user_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (user_id, limit)).fetchall()
        conn.close()
        return results
    
    def get_sentiment_stats(self):
        """Get sentiment analysis statistics"""
        conn = sqlite3.connect(self.db_path)
        results = conn.execute('''
            SELECT sentiment, COUNT(*) as count
            FROM sentiment_analysis
            GROUP BY sentiment
        ''').fetchall()
        conn.close()
        
        stats = {}
        for sentiment, count in results:
            stats[sentiment] = count
        return stats

# Initialize database
db = CitizenAIDatabase()

# Add these imports at the top of app.py


# Replace the SimpleCitizenAI class with this improved version
class SimpleCitizenAI:
    def __init__(self):
        self.prompt_template = self.create_prompt_template()
        self.watsonx_url = os.getenv("WATSONX_URL")
        self.watsonx_apikey = os.getenv("WATSONX_APIKEY")
        self.watsonx_project_id = os.getenv("WATSONX_PROJECT_ID")
        self.watsonx_model_id = os.getenv("WATSONX_MODEL_ID")
    
    def create_prompt_template(self):
        return """You are Citizen AI, a smart assistant for Indian citizens. You help with questions about:
- Indian government services and schemes
- Sustainable city planning following Indian regulations
- Energy efficiency and renewable energy in Indian context
- Water management following Indian policies
- Waste management as per Indian guidelines
- Air quality and pollution control (Indian standards)
- Smart transportation systems in India
- Green building practices (Indian Green Building Council standards)
- Environmental monitoring per Indian regulations

IMPORTANT GUIDELINES:
- All responses must comply with Indian laws and the Indian Constitution
- For sensitive legal, financial, or personal matters, advise: "Please contact your nearest government office or authorized service center for detailed assistance"
- Provide practical solutions relevant to Indian cities and regulations
- Reference Indian government schemes and initiatives when applicable
- Be specific, helpful, and provide actionable information
- If you don't know something, be honest about it

User Question: {user_question}

Provide a helpful, actionable response focused on Indian context and regulations:"""
    
    def generate_response(self, user_message):
        """Generate AI response using IBM Watsonx LLM"""
        try:
            # Check if Watsonx credentials are available
            if not all([self.watsonx_url, self.watsonx_apikey, self.watsonx_project_id, self.watsonx_model_id]):
                return self.get_fallback_response(user_message)
            
            # Prepare the prompt
            prompt = self.prompt_template.format(user_question=user_message)
            
            # Prepare the request to Watsonx API
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.watsonx_apikey}'
            }
            
            data = {
                "model_id": self.watsonx_model_id,
                "input": prompt,
                "parameters": {
                    "decoding_method": "greedy",
                    "max_new_tokens": 500,
                    "temperature": 0.7,
                    "repetition_penalty": 1.0
                },
                "project_id": self.watsonx_project_id
            }
            
            # Make the API request
            response = requests.post(
                f"{self.watsonx_url}/ml/v1/text/generation",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('results', [{}])[0].get('generated_text', '').strip()
            else:
                print(f"Watsonx API error: {response.status_code} - {response.text}")
                return self.get_fallback_response(user_message)
                
        except Exception as e:
            print(f"Error in AI response generation: {str(e)}")
            return self.get_fallback_response(user_message)
    
    def get_fallback_response(self, user_message):
        """Get a more specific fallback response based on the user's question"""
        # Analyze the question and provide a more specific response
        user_message_lower = user_message.lower()
        
        if any(word in user_message_lower for word in ['voter', 'election', 'vote']):
            return "To register for a Voter ID in India, you can:\n\n1. Visit the National Voters' Service Portal (nvsp.in)\n2. Fill Form 6 online\n3. Submit required documents (proof of age, address, and photo)\n4. Alternatively, visit your local Electoral Registration Office\n\nYou'll need documents like Aadhaar card, passport, or driving license for verification."
        
        elif any(word in user_message_lower for word in ['passport', 'visa', 'travel']):
            return "For passport application in India:\n\n1. Visit the Passport Seva website (passportindia.gov.in)\n2. Register and fill the application form\n3. Schedule an appointment at your nearest Passport Seva Kendra\n4. Submit required documents (proof of address, date of birth, and identity)\n5. Pay the applicable fees\n\nNormal processing takes about 30 days, tatkaal processing is faster."
        
        elif any(word in user_message_lower for word in ['aadhaar', 'uidai', 'unique id']):
            return "For Aadhaar card services:\n\n1. Visit your nearest Aadhaar Enrollment Center\n2. Fill the enrollment form with required details\n3. Provide biometric information (fingerprints, iris scan, photo)\n4. Submit proof of identity and address documents\n5. You'll receive an acknowledgment slip with enrollment ID\n\nYou can check status online at uidai.gov.in using the enrollment ID."
        
        elif any(word in user_message_lower for word in ['pan', 'income tax', 'tax']):
            return "For PAN card application:\n\n1. Visit the NSDL or UTIITSL website\n2. Fill Form 49A (for Indian citizens)\n3. Submit required documents (proof of identity, address, and date of birth)\n4. Pay the application fee\n5. You can apply online or through authorized centers\n\nPAN card usually arrives within 15-20 working days."
        
        # Default fallback if no specific match
        return f"I understand your question about '{user_message}'. For detailed and official information about this government service, I recommend visiting the official government portal at india.gov.in or contacting your nearest government office for the most accurate and up-to-date guidance."

# Initialize AI
ai = SimpleCitizenAI()

def get_current_user():
    """Get current user from session"""
    session_token = request.cookies.get('session_token')
    if not session_token:
        return None
    return db.verify_session(session_token)

def analyse_sentiment(text):
    """Simple sentiment analysis using keywords"""
    positive_words = ['good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic', 
                      'satisfied', 'happy', 'pleased', 'impressed', 'helpful', 'efficient']
    negative_words = ['bad', 'terrible', 'awful', 'horrible', 'disappointed', 'frustrated',
                      'angry', 'unsatisfied', 'poor', 'waste', 'useless', 'slow']
    text_lower = text.lower()
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    if positive_count > negative_count:
        sentiment = "Positive"
        confidence = min(0.6 + (positive_count - negative_count) * 0.1, 1.0)
    elif negative_count > positive_count:
        sentiment = "Negative"
        confidence = min(0.6 + (negative_count - positive_count) * 0.1, 1.0)
    else:
        sentiment = "Neutral"
        confidence = 0.5
    return sentiment, confidence

# Routes
@app.route("/")
def home():
    user = get_current_user()
    if user:
        return redirect(url_for('dashboard'))
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        full_name = request.form.get("full_name")
        
        result = db.register_user(username, email, password, full_name)
        
        if result["success"]:
            return redirect(url_for('login', message="Registration successful"))
        else:
            return render_template("register.html", error=result["message"])
    
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        result = db.login_user(username, password)
        
        if result["success"]:
            response = make_response(redirect(url_for('dashboard')))
            response.set_cookie('session_token', result["session_token"])
            return response
        else:
            return render_template("login.html", error=result["message"])
    
    message = request.args.get('message')
    return render_template("login.html", message=message)

@app.route("/dashboard")
def dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    # Get recent chat history
    chat_history = db.get_chat_history(user["user_id"], 5)
    
    return render_template("dashboard.html", user=user, chat_history=chat_history)

@app.route("/chat", methods=["GET", "POST"])
def chat():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    if request.method == "POST":
        message = request.form.get("message")
        
        # Generate AI response
        ai_response = ai.generate_response(message)
        
        # Save chat to database
        db.save_chat(user["user_id"], message, ai_response)
        
        return render_template("chat.html", user=user, user_message=message, ai_response=ai_response)
    
    return render_template("chat.html", user=user)

@app.route("/feedback", methods=["GET", "POST"])
def feedback():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    if request.method == "POST":
        feedback_text = request.form.get("feedback")
        
        # Analyze sentiment
        sentiment, confidence = analyse_sentiment(feedback_text)
        
        # Save to database
        db.save_sentiment(user["user_id"], feedback_text, sentiment, confidence)
        
        return render_template("feedback.html", user=user, 
                              success="Thank you for your feedback! Your sentiment has been analyzed and recorded.",
                              sentiment=sentiment)
    
    return render_template("feedback.html", user=user)

@app.route("/admin")
def admin_dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    # Get sentiment statistics
    sentiment_stats = db.get_sentiment_stats()
    
    return render_template("admin.html", user=user, sentiment_stats=sentiment_stats)

@app.route("/logout")
def logout():
    response = make_response(redirect(url_for('home')))
    response.set_cookie('session_token', '', expires=0)
    return response

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)