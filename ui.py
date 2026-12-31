import os
import json
import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv

# Try loading from standard .env paths
load_dotenv()
env_file_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_file_path, override=True)

# Also explicitly read .env to catch custom variable names like API_KEY instead of OPENAI_API_KEY
if os.path.exists(env_file_path):
    with open(env_file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if '=' in line and not line.strip().startswith('#'):
                parts = line.strip().split('=', 1)
                if len(parts) == 2:
                    k, v = parts[0].strip(), parts[1].strip().strip('\'"')
                    os.environ[k] = v

# Fallback checking multiple possible key names
API_KEY = (
    os.getenv("OPENAI_API_KEY") or 
    os.getenv("API_KEY") or 
    os.environ.get("OPENAI_API_KEY") or 
    os.environ.get("API_KEY")
)
BASE_URL = os.getenv("BASE_URL") or os.environ.get("BASE_URL")
MODEL_NAME = os.getenv("MODEL") or os.environ.get("MODEL") or "gpt-4o-mini"

st.set_page_config(page_title="Fannetameer Architecture AI Bot", page_icon="🏗️", layout="wide")
st.title("🏗️ Fannetameer Architecture AI Bot")
st.markdown("Ask me anything about architecture projects, designers, or materials!")

# Check credentials in sidebar if missing
if not API_KEY:
    st.sidebar.warning("⚠️ API Key not found in .env. Please enter it below:")
    user_api_key = st.sidebar.text_input("API Key", type="password")
    if user_api_key:
        API_KEY = user_api_key
        os.environ["OPENAI_API_KEY"] = user_api_key

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "potential_customers" not in st.session_state:
    st.session_state.potential_customers = []

# Chat interface
def get_ai_response(messages):
    """Get AI response from OpenAI with system prompt."""
    if not API_KEY:
        raise ValueError("Missing API Key. Please configure your .env file or enter it in the sidebar.")
        
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL if BASE_URL else None)
    
    # Build system prompt with project knowledge
    prompt_path = os.path.join(os.path.dirname(__file__), "prompt.txt")
    if os.path.exists(prompt_path):
        with open(prompt_path, encoding="utf-8") as file:
            system_prompt = file.read()
    else:
        system_prompt = "You are an AI assistant for Fannetameer Architecture."
    
    # Build messages
    all_messages = [{"role": "system", "content": system_prompt}]
    all_messages.extend(messages)
    
    reply = client.chat.completions.create(
        model=MODEL_NAME,
        messages=all_messages,
        temperature=0.3,
    )
    return reply.choices[0].message.content

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Handle user input
if prompt := st.chat_input("Ask about architecture projects..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Get AI response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = get_ai_response(st.session_state.messages)
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            except Exception as e:
                error_msg = f"Error communicating with AI: {e}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
    
    # Simple lead qualification
    if any(keyword in prompt.lower() for keyword in ["meeting", "book", "visit", "contact", "price", "hire"]):
        st.session_state.potential_customers.append({
            "query": prompt,
            "timestamp": "Now"
        })

# Sidebar actions
with st.sidebar:
    st.markdown("## Actions")
    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.rerun()
    
    if st.session_state.potential_customers:
        st.markdown("### Potential Customers (Leads)")
        for i, customer in enumerate(st.session_state.potential_customers, 1):
            st.markdown(f"{i}. {customer['query'][:40]}...")
