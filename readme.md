# AIOps Autonomous Agent with LangGraph

## 📌 Overview
This project implements an autonomous AIOps (Artificial Intelligence for IT Operations) agent built with **LangGraph** and Python. The agent is designed to monitor, diagnose, and resolve infrastructure issues by interacting with a MySQL database and Docker daemon. 

It features a **Human-in-the-Loop** architecture, ensuring that safe operations (like checking logs or DB locks) are executed autonomously, while critical operations (like stopping containers or pulling images) are routed for human approval. A multithreaded Python producer is also included to simulate and feed real-time events into the database.

## 🏗️ Architecture & Features
*   **The Brain**: Powered by the OpenAI-compatible `nvidia/nemotron-3-ultra-550b-a55b:free` model via OpenRouter.
*   **State Management**: Uses LangGraph's `MessagesState` for rigorous conversational tracking and context retention.
*   **Multithreaded Producer**: A Python worker script that establishes thread-safe database connections (isolating `Session` instances per thread) to ingest events without transaction collisions.
*   **Infrastructure as Code**: Fully containerized environment via Docker Compose, including a built-in reverse tunnel to expose the local LangGraph API securely.

### 🛠️ Agent Tools Toolkit
*   **Safe Tools (Autonomous execution)**: `check_db_locks`, `kill_db_session`, `list_containers`, `get_container_logs`.
*   **Critical Tools (Human approval required)**: `restart_container`, `start_container`, `stop_container`, `remove_container`, `pull_docker_image`, `push_docker_image`.

---

## 🚀 Getting Started

### 1. Prerequisites
*   Docker and Docker Compose installed.
*   A [LangSmith](https://smith.langchain.com/) account for observability.
*   An [OpenRouter](https://openrouter.ai/) account for the LLM API.

### 2. Environment Variables
Create a `.env` file in the root directory and configure the following keys:
```env
OPENROUTER_API_KEY=your_openrouter_key
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key
LANGCHAIN_PROJECT=poc_langchain_agent
LANGGRAPH_AUTH_TYPE=noop
LANGGRAPH_API_URL=http://localhost:2024
```

### 3. Running the Environment
Start the infrastructure using Docker Compose:
```bash
docker-compose up -d
```

---

## 🧪 Testing the Agent

To trigger a new execution in the **LangGraph Studio**, you must use a JSON format that respects the agent's expected state schema. 

Copy and paste the exact object below into the **Input** field of the Studio:

```json
{
  "role": "user",
  "content": "Check the status of the servers"
}
```

> **Technical Note:** The graph is configured to receive the message object directly at the input node. Wrapping this in envelope keys (like `{"messages": [...]}`) will cause a structure error (`MESSAGE_COERCION_FAILURE`) due to schema divergence.

---

## 🔧 Connectivity Troubleshooting (Local Network Access)

This project uses **LangGraph Studio**, which functions as a web UI (hosted in the cloud by LangSmith) connecting directly to your local backend API (port `2024`).

Due to Google Chrome's **Private Network Access (PNA)** security policies, requests from secure `https` sites to local `http` addresses are blocked by default to mitigate CSRF risks. If you receive a `Failed to fetch` or `403 Forbidden` error when accessing the Studio, you have two options:

### Browser Adjustment
If you prefer connecting directly to `localhost`, you must allow the LangSmith UI to bypass network checks:
1. Access `chrome://flags/#block-insecure-private-network-requests` in your browser.
2. Set the flag to **Disabled**.
3. Relaunch your browser.
*(Alternatively, you can access the site settings via the padlock icon and allow **Local network access** for `smith.langchain.com`)*.

> For more technical details on why the browser intercepts this traffic, refer to the official Chrome documentation on [Local Network Access](https://developer.chrome.com/blog/local-network-access?hl=en).