# Fann-e-Tameer Architecture AI Assistant

An intelligent chat widget and backend service built for **Fann-e-Tameer Sada Architecture**. The bot helps visitors navigate services, schedule consultations, and answer inquiries, while automatically extracting and managing high-priority client leads.

---

## Features

- **Conversational AI:** Context-aware assistant powered by OpenAI to guide visitors through architectural services and meeting bookings.
- **Automated Lead Extraction:** Parses contact details (name, email, phone number) directly from user messages using regex patterns.
- **Smart Lead Deduplication & Tracking:** Session-aware lead management (`leads.json`) that updates contact info in-place and preserves high-priority intent keywords (`urgent`, `book`, `price`, `meeting`).
- **Notification Pipeline:** Dispatches background email and WhatsApp alerts when new leads are captured or updated.
- **Admin Dashboard API:** Protected `/leads` endpoint with key-based authentication (`x-admin-key`).
- **Atomic Persistence:** Uses temporary file swap patterns and thread-safe locking to prevent JSON corruption during concurrent requests.

---

## Tech Stack

- **Backend:** FastAPI, Uvicorn
- **Language:** Python 3.10+
- **LLM Client:** OpenAI Python SDK
- **Data Store:** Atomic JSON file storage (`leads.json`)
- **Integrations:** Gmail SMTP, Twilio API

---

## Project Structure

```text
step_4_checked/
├── main.py              # FastAPI application, routing, and lead management
├── prompt.txt           # System instructions and behavior guide for the AI
├── index.html           # Frontend chat interface and session handler
├── leads.json           # Local storage for captured leads (auto-generated)
├── requirements.txt     # Python package dependencies
├── .env                 # Environment secrets and credentials (API keys)
└── README.md            # Project documentation
```

---

## Getting Started

### 1. Prerequisites

- Python 3.10 or higher
- An OpenAI API Key (or OpenAI-compatible base URL)

### 2. Environment Setup

Create a virtual environment and activate it:

```bash
# Create virtual environment
python -m venv .venv

# Activate on Windows (cmd/bash)
source .venv/Scripts/activate  # or .venv\Scripts\activate in cmd
```

Install dependencies:

```bash
pip install fastapi uvicorn openai python-dotenv
```

### 3. Configuration (.env)

Create a `.env` file in the root directory:

```env
OPENAI_API_KEY=your_openai_api_key_here
ADMIN_API_KEY=your_admin_secret_key_here

# Notification settings (Optional / As configured)
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
```

---

## Running the Server

Start the FastAPI application using Uvicorn:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The server will be accessible at `http://127.0.0.1:8000`.

---

## API Reference

### Health Check
- **GET** `/`
  - Returns backend status (`{"status": "online"}`).

### Chat Endpoint
- **POST** `/chat`
  - Processes chat messages, updates/saves leads, triggers notifications, and returns the model response.
  - **Body format:**
    ```json
    {
      "session_id": "optional-uuid",
      "messages": [
        {"role": "user", "content": "I need a quote for an architectural plan. My email is user@example.com"}
      ]
    }
    ```

### Leads Management (Admin)
- **GET** `/leads`
  - Retrieves all saved leads from `leads.json`.
  - **Header Required:** `x-admin-key: <ADMIN_API_KEY>`
