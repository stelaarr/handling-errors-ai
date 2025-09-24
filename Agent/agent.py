# agent.py
import os
import time
import json
from dotenv import load_dotenv
from client.api_client import APIClient
from openai import AzureOpenAI
from datetime import datetime, timezone, timedelta

# Load env vars
from dotenv import load_dotenv
load_dotenv()

# Initialize Azure OpenAI client with your credentials
llm_fault_agent = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),)

# Initialize API client
client = APIClient()

# Retry function for failed API calls (5xx errors)
def api_call_with_retries(func, *args, **kwargs):
    MAX_RETRIES = 5
    BACKOFF_FACTOR = 0.5
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = func(*args, **kwargs)
            if resp.status_code >= 500:
                raise Exception(f"Server error {resp.status_code}")
            return resp
        except Exception as e:
            if attempt == MAX_RETRIES:
                raise
            sleep_time = BACKOFF_FACTOR * (2 ** (attempt - 1))
            print(f"{e}, retrying in {sleep_time:.1f}s... (attempt {attempt})")
            time.sleep(sleep_time)

def handle_business_error(resp):
    try:
        detail = resp.json()
    except:
        detail = resp.text

    if resp.status_code == 404:
        print("❌ Ticket not found. Please check the ticket ID.")
    elif resp.status_code == 422:
        print(f"⚠️ Validation error: {detail.get('detail', detail)}")
    else:
        print(f"⚠️ Business error {resp.status_code}: {detail}")

# Helper function to check recent duplicates within 1 minute to avoid duplicates for system failure and retrying
def is_recent_duplicate(ticket, title, description, minutes=1):
    if ticket["title"].strip().lower() == title.strip().lower() and \
       ticket["description"].strip().lower() == description.strip().lower():
        
        created_time = datetime.fromisoformat(ticket["created"].replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        if now - created_time < timedelta(minutes=minutes):
            return True
    return False


# Prompt template for the LLM
def create_llm_prompt(user_input):
    prompt = (
        f"Interpret this instruction and respond ONLY with the action to perform and parameters in JSON:\n{user_input}\n"
        "Valid actions: CREATE, LIST, GET, UPDATE, DELETE.\n"
        "Example JSON response: {'action': 'CREATE', 'title': 'Keyboard issue', 'description': 'Keys not working'}"
    )
    return prompt

# Ask the LLM what to do
def ask_llm(user_input):

    response = llm_fault_agent.chat.completions.create(
        model="gpt-4o-mini",  # one of your allowed deployments
        messages=[
            {"role": "system", "content": "You are a helpful assistant for IT ticket management."},
            {"role": "user", "content": create_llm_prompt(user_input)}
        ],
        temperature=0,
        response_format={"type": "json_object"}  
    )
    content = response.choices[0].message.content
    try:
        action_json = json.loads(content)
    except json.JSONDecodeError:
        raise ValueError(f"LLM returned invalid JSON: {content}")
    return action_json

def execute_action(action_json):
    action = action_json.get("action")
    try:
        if action == "CREATE":
            title = action_json.get("title")
            description = action_json.get("description")

            #check if ticket already exists
            existing = api_call_with_retries(client.list_tickets, None)
            if existing.status_code == 200:
                for t in existing.json():
                    if is_recent_duplicate(t, t["title"],  t["description"], minutes=1):
                        print("⚠️ Duplicate detected: Ticket already exists.")
                        print(f"ID: {t['id']}\nTitle: {t['title']}\nStatus: {t['status']}")
                        return

            resp = api_call_with_retries(client.create_ticket, title, description)
            if 200 <= resp.status_code < 300:
                ticket = resp.json()
                print("✅ Ticket created successfully!")
                print(f"ID: {ticket['id']}\nTitle: {ticket['title']}\nStatus: {ticket['status']}")
            elif 400 <= resp.status_code < 500:
                handle_business_error(resp)

        elif action == "LIST":
            status = action_json.get("status")            
            status = status.upper() if status else None  # normalize
            resp = api_call_with_retries(client.list_tickets, status)
            if 200 <= resp.status_code < 300:
                tickets = resp.json()
                if status:
                    tickets = [t for t in tickets if t["status"].upper() == status]

                #print(status, tickets)
                if not tickets:
                    print("ℹ️ No tickets found.")
                else:
                    print(f"📋 {len(tickets)} ticket(s) found:")
                    for t in tickets:
                        print(f"- {t['id']}: {t['title']} (status: {t['status']})")
            elif 400 <= resp.status_code < 500:
                handle_business_error(resp)

        elif action == "GET":
            ticket_id = action_json.get("ticket_id")
            resp = api_call_with_retries(client.get_ticket, ticket_id)
            if 200 <= resp.status_code < 300:
                t = resp.json()
                print(f"🎫 Ticket {t['id']}: {t['title']}\nStatus: {t['status']}\nDescription: {t['description']}")
            elif 400 <= resp.status_code < 500:
                handle_business_error(resp)

        elif action == "UPDATE":
            ticket_id = action_json.get("ticket_id")
            update_fields = {k: v for k, v in action_json.items() if k in ["title", "description", "status", "resolution", "comments"]}
            # normalize status
            if "status" in update_fields and update_fields["status"]:
                update_fields["status"] = update_fields["status"].upper()

            resp = api_call_with_retries(client.update_ticket, ticket_id, **update_fields)
            if 200 <= resp.status_code < 300:
                t = resp.json()
                print(f"🔄 Ticket {t['id']} updated successfully! Status: {t['status']}")
            elif 400 <= resp.status_code < 500:
                handle_business_error(resp)

        elif action == "DELETE":
            ticket_id = action_json.get("ticket_id")
            resp = api_call_with_retries(client.delete_ticket, ticket_id)
            if 200 <= resp.status_code < 300:
                print(f"🗑️ Ticket {ticket_id} deleted successfully.")
            elif 400 <= resp.status_code < 500:
                handle_business_error(resp)

        else:
            print(f"Unknown action: {action}")

    except Exception as e:
        print(f"⚠️ Error executing action: {e}")


# CLI loop
def run_cli():
    print("Ticketing Agent CLI (type 'exit' to quit)")
    while True:
        user_input = input("\nEnter instruction: ")
        if user_input.lower() in ["exit", "quit"]:
            break
        try:
            action_json = ask_llm(user_input)
            execute_action(action_json)
        except Exception as e:
            print(f"Error processing request: {e}")

if __name__ == "__main__":
    run_cli()
