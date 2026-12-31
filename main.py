import os
import json
import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from openai import OpenAI
from dotenv import load_dotenv

# --- Environment Setup ---
load_dotenv()
env_file_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_file_path, override=True)

if os.path.exists(env_file_path):
    with open(env_file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if '=' in line and not line.strip().startswith('#'):
                parts = line.strip().split('=', 1)
                if len(parts) == 2:
                    k, v = parts[0].strip(), parts[1].strip().strip('"\'')
                    os.environ[k] = v

API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("API_KEY")
BASE_URL = os.getenv("BASE_URL")
MODEL_NAME = os.getenv("MODEL") or "gpt-4o-mini"
LEADS_FILE = "leads.json"

# SMTP & WhatsApp Configuration
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_SENDER = os.getenv("SMTP_SENDER", "no-reply@fannetameer.com")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
TWILIO_WHATSAPP_TO = os.getenv("TWILIO_WHATSAPP_TO", "")

ADMIN_EMAIL = os.getenv("EMAIL") or os.getenv("ADMIN_EMAIL") or os.getenv("EMAIL_NOTIFY_TO") or "admin@fannetameer.com"
WHATSAPP_NUMBER = os.getenv("PHONE_NUMBER") or os.getenv("WHATSAPP_NUMBER") or "+923****0000"

# Simple session tracking for lead deduplication
LEAD_SESSIONS = {}  # session_id -> lead_id map

app = FastAPI(title="Fannetameer Architecture AI API", version="1.3")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[Message]
    session_id: Optional[str] = "default"

# --- Notification & Workflow Helpers ---
def send_email_alert(lead_info):
    """Send actual email via SMTP."""
    try:
        import smtplib
        from email.mime.text import MIMEText
        
        sender = SMTP_SENDER
        receiver = ADMIN_EMAIL
        
        if not SMTP_PASSWORD:
            print(f"⚠️ SMTP_PASSWORD not set - email not sent. Set SMTP_PASSWORD in .env")
            print(f"📧 Would send to {receiver} with subject: New Lead Alert! ({lead_info['priority']} Priority)")
            return
        
        msg = MIMEText(f"""
        🚨 New Lead Alert!
        
        Name: {lead_info.get('name', 'Not provided')}
        Email: {lead_info.get('email', 'Not provided')}
        Phone: {lead_info.get('phone', 'Not provided')}
        Query: {lead_info['query']}
        Priority: {lead_info['priority']}
        Time: {lead_info['timestamp']}
        """)
        
        msg['Subject'] = f"New Lead Alert! ({lead_info['priority']} Priority)"
        msg['From'] = sender
        msg['To'] = receiver
        
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(sender, SMTP_PASSWORD)
            server.send_message(msg)
        
        print(f"✅ Email sent to {ADMIN_EMAIL}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

def send_whatsapp_alert(lead_info):
    """Send actual WhatsApp message via Twilio."""
    try:
        from twilio.rest import Client
        
        if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_WHATSAPP_TO):
            print(f"⚠️ Twilio credentials not set - WhatsApp message not sent.")
            print(f"💬 [WHATSAPP OUTBOUND MESSAGE (SIMULATED)]")
            print(f"To: {TWILIO_WHATSAPP_TO}")
            print(f"Message: 🚨 New Lead! Name: {lead_info.get('name', 'Visitor')} | Contact: {lead_info.get('email', '')} {lead_info.get('phone', '')} | Inquiry: {lead_info['query']} | Priority: {lead_info['priority']}")
            return
        
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_FROM,
            body=f"🚨 New Lead! Name: {lead_info.get('name', 'Visitor')} | Inquiry: {lead_info['query']} | Priority: {lead_info['priority']}",
            to=TWILIO_WHATSAPP_TO
        )
        print(f"✅ WhatsApp message sent: {message.sid}")
    except Exception as e:
        print(f"❌ Failed to send WhatsApp: {e}")

# --- Persistence & Lead Extraction Helpers ---
def extract_contact_info(text: str):
    import re
    # Extract email
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    # Extract phone
    phone_match = re.search(r'(\+?\d{10,13}|\d{3}[-\.\s]??\d{3}[-\.\s]??\d{4})', text)
    
    # Try to extract name if user mentions "My name is X" or "I am X"
    name_match = re.search(r'(?:my name is|i am)\s+([a-zA-Z\s]+?)(?:\s+(?:and|for|interested|in|about|with|\.)|$)', text, re.IGNORECASE)
    
    return {
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
        "name": name_match.group(1).strip() if name_match else None
    }

def deduplicate_lead(session_id: str, lead_data: dict) -> dict:
    """Update existing lead if same session, otherwise append new."""
    global LEAD_SESSIONS
    
    leads = []
    if os.path.exists(LEADS_FILE):
        try:
            with open(LEADS_FILE, "r", encoding="utf-8") as f:
                leads = json.load(f)
        except:
            leads = []
            
    if session_id in LEAD_SESSIONS:
        # Update existing lead in leads.json
        lead_id = LEAD_SESSIONS[session_id]
        target_lead = None
        for lead in leads:
            if lead.get("id") == lead_id:
                # Merge new contact info into existing lead
                if lead_data.get("email") and not lead.get("email"):
                    lead["email"] = lead_data["email"]
                if lead_data.get("phone") and not lead.get("phone"):
                    lead["phone"] = lead_data["phone"]
                # Preserve existing high-priority query (e.g., "I need to book immediately")
                # Only update query if existing lead doesn't already have a high-priority intent
                existing_query = lead.get("query", "")
                new_query = lead_data.get("query", "")
                lead["query"] = new_query if not existing_query or \
                    not any(kw in existing_query.lower() for kw in ["urgent", "now", "immediately", "quick", "price", "hire", "meeting", "book"]) else existing_query
                lead["timestamp"] = datetime.datetime.now().isoformat()
                lead["priority"] = lead_data.get("priority", lead["priority"])
                lead["status"] = "Updated Lead"
                target_lead = lead
                break
        
        with open(LEADS_FILE, "w", encoding="utf-8") as f:
            json.dump(leads, f, indent=2)
        
        print(f"DEBUG: Updated existing lead {lead_id} for session {session_id}")
        if target_lead:
            send_email_alert(target_lead)
            send_whatsapp_alert(target_lead)
        return target_lead or lead_data
    else:
        # New lead - append and track session
        new_id = len(leads) + 1
        lead_data["id"] = new_id
        lead_data["status"] = "New Lead"
        leads.append(lead_data)
        
        with open(LEADS_FILE, "w", encoding="utf-8") as f:
            json.dump(leads, f, indent=2)
        
        # Track this session
        LEAD_SESSIONS[session_id] = new_id
        
        print(f"DEBUG: Created new lead {new_id} for session {session_id}")
        send_email_alert(lead_data)
        send_whatsapp_alert(lead_data)
        return lead_data

def save_lead(query: str, session_id: str = "default"):
    """Save lead only when user explicitly provides contact intent, with deduplication."""
    contact = extract_contact_info(query)
    
    # Define trigger keywords for high priority
    trigger_keywords = ["book", "appointment", "schedule", "consultation", "project", "inquiry", "urgent", "now", "immediately", "quick", "price", "hire"]
    
    priority = "High" if any(kw in query.lower() for kw in trigger_keywords) else "Medium"
    
    lead_data = {
        "timestamp": datetime.datetime.now().isoformat(),
        "name": contact["name"],
        "email": contact["email"],
        "phone": contact["phone"],
        "query": query,
        "priority": priority
    }
    
    # Only save if there's actual contact info or high-priority intent
    if contact["email"] or contact["phone"] or priority == "High":
        deduplicate_lead(session_id, lead_data)
    else:
        print(f"DEBUG: No lead saved - no contact info or high-priority intent in query: {query[:50]}...")

# --- Endpoints ---
@app.get("/")
def read_root():
    return {"status": "online", "model": MODEL_NAME, "admin_email": ADMIN_EMAIL, "whatsapp": WHATSAPP_NUMBER}

@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    if not API_KEY:
        raise HTTPException(status_code=500, detail="Missing API Key in environment.")
    
    try:
        client = OpenAI(api_key=API_KEY, base_url=BASE_URL if BASE_URL else None)
        
        prompt_path = os.path.join(os.path.dirname(__file__), "prompt.txt")
        system_prompt = "You are an AI assistant for Fannetameer Architecture."
        if os.path.exists(prompt_path):
            with open(prompt_path, encoding="utf-8") as file:
                system_prompt = file.read()
        
        all_messages = [{"role": "system", "content": system_prompt}]
        for msg in request.messages:
            all_messages.append({"role": msg.role, "content": msg.content})
        
        reply = client.chat.completions.create(
            model=MODEL_NAME,
            messages=all_messages,
            temperature=0.3,
        )
        
        assistant_reply = reply.choices[0].message.content
        
        # Get last user message and session identifier
        last_user_msg = request.messages[-1].content if request.messages else ""
        lower_msg = last_user_msg.lower()
        session_id = request.session_id if hasattr(request, 'session_id') and request.session_id else "default"
        
        # PRIORITY 1: If user asks about forms/links/booking info -> provide helpful response, NO lead capture
        form_keywords = ["form", "link", "website", "navigate", "book", "appointment", "schedule"]
        if any(kw in lower_msg for kw in form_keywords):
            # Provide helpful response about forms/links but DON'T capture lead
            return {"response": assistant_reply}
        
        # PRIORITY 2: If user provides actual contact info (email/phone) -> save/update lead
        if extract_contact_info(last_user_msg)["email"] or extract_contact_info(last_user_msg)["phone"]:
            save_lead(last_user_msg, session_id)
        
        # PRIORITY 3: If user uses high-priority intent keywords -> save lead
        high_priority_keywords = ["urgent", "now", "immediately", "quick", "price", "hire"]
        if any(kw in lower_msg for kw in high_priority_keywords):
            save_lead(last_user_msg, session_id)
        
        return {"response": assistant_reply}
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/leads")
def get_leads():
    if os.path.exists(LEADS_FILE):
        with open(LEADS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)