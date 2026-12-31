#!/usr/bin/env python3
"""Test script to verify query preservation in lead deduplication."""
import sys
sys.path.insert(0, '/c/Users/NewMoon/Downloads/bootCampLabs/New_Bootcamp/class_activity_quiz/step_4_checked')

import json
from main import deduplicate_lead, load_leads, save_lead, extract_contact_info, send_email_alert

# Clean test environment
import os
leads_file = '/c/Users/NewMoon/Downloads/bootCampLabs/New_Bootcamp/class_activity_quiz/step_4_checked/leads.json'
if os.path.exists(leads_file):
    os.remove(leads_file)

print("=== Testing Query Preservation ===\n")

# Simulate user interaction
turns = [
    {
        "role": "user",
        "content": "Hi, I want to book a meeting for project consultation"
    },
    {"role": "user", "content": "My name is John Smith"},
    {"role": "user", "content": "My email is john@example.com"},
    {"role": "user", "content": "My phone number is +9231234567890"},
]

session_id = "test_session_123"

for i, turn in enumerate(turns):
    content = turn["content"]
    
    # Extract contact info
    contact = extract_contact_info(content)
    query = content
    
    # Determine priority
    high_priority_keywords = ["urgent", "now", "immediately", "quick", "price", "hire"]
    trigger_keywords = ["book", "appointment", "schedule", "consultation", "project", "inquiry", "urgent", "now", "immediately", "quick", "price", "hire"]
    
    priority = "High" if any(kw in query.lower() for kw in trigger_keywords) else "Medium"
    
    lead_data = {
        "session_id": session_id,
        "query": query,
        "name": contact.get("name"),
        "email": contact.get("email"),
        "phone": contact.get("phone"),
        "priority": priority,
    }
    
    print(f"Turn {i+1}: {content[:50]}...")
    print(f"  -> Query: {query[:50]}...")
    print(f"  -> Priority: {priority}")
    print(f"  -> Name: {contact.get('name')}")
    print(f"  -> Email: {contact.get('email')}")
    print(f"  -> Phone: {contact.get('phone')}")
    
    # Save lead
    leads = load_leads()
    old_query = None
    if session_id in leads and leads[session_id]:
        old_query = leads[session_id].get("query", "")[:50]
    
    save_lead(lead_data)
    
    # Re-load to show result
    leads = load_leads()
    saved_lead = leads.get(session_id, {})
    print(f"  -> After save - Query: {saved_lead.get('query', '')[:50]}...")
    print(f"  -> After save - Priority: {saved_lead.get('priority', 'N/A')}")
    print()

print("=== Final Lead JSON ===")
with open(leads_file, 'r') as f:
    data = json.load(f)
    print(json.dumps(data.get(session_id, {}), indent=2))