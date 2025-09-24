# HandlingErrorsAI

## 📖 Overview
This project implements an **Error Handling GenAI Agent System**. It consists of:
- A **mock API server** that simulates a ticketing system with random latency and intermittent failures.
- An **AI agent** that interacts with the API to help users manage tickets reliably, even under faulty network conditions.


---

### **Mock API**
  - Manage tickets with properties: `id`, `title`, `description`, `created`, `status`, `resolution`, `comments`, `timestamps`.
  - Simulated latency (0.25–2s).
  - ~25% random 5xx failures.
  - Validation errors for invalid IDs and invalid statuses.

### **GenAI Agent**
  - Perform all CRUD operations on tickets.
  - Handle API failures with retries (e.g., exponential backoff).
  - Interpret 4xx business logic errors and explain them clearly to the user.
  - Provide a CLI for user interaction.

---

## ⚙️ Project Setup


### 1. Clone the repository
```
git clone https://github.com/<your-username>/HandlingErrorsAI.git
cd HandlingErrorsAI
```

2. Create environment and install dependencies
```
pip install -r requirements.txt
```
4. Set up API credentials: create a `.env` file in the root directory and add your LLM API credentials, e.g.:
```
OPENAI_API_KEY=your_api_key_here
```
4. Run the system: start the Mock API server:
```
uvicorn API.main:app --reload --port 8000
```

Start the Agent CLI:
```
python -m Agent.agent
```
### 🧑‍💻 Usage Examples

Once running, you can interact with the CLI. Example requests:

- Create a new ticket:
```
Create a new ticket about SAP being down
```
- Retrieve all open tickets:
```
list all tickets with status resolved
```
- Get details of a ticket:
```
get ticket_id [899a77a-ceed-4015-8ea3-f09443233971]
```
- Update a ticket:

```
update get ticket_id [899a77a-ceed-4015-8ea3-f09443233971] to status
resolved and as resolution add [bug fixed, SAP is running again]
```




