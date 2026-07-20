import os
import docker
import pymysql
from typing import Annotated, Literal
from typing_extensions import TypedDict
from dotenv import load_dotenv

from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool

load_dotenv()

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]

@tool
def check_db_locks() -> str:
    """Checks if there are long transactions locking the MySQL database."""
    print("\n[TOOL] Executing check_db_locks...")
    try:
        conn = pymysql.connect(host='mysql', user='root', password='root', database='event')
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("SELECT trx_mysql_thread_id, trx_state, trx_query FROM information_schema.innodb_trx;")
            locks = cursor.fetchall()
        conn.close()
        
        if not locks:
            return "No locks found in the database."
        return f"Locks found: {locks}"
    except Exception as e:
        return f"Error accessing the database: {str(e)}"

@tool
def kill_db_session(thread_id: int) -> str:
    """Kills a specific connection in the database (Autonomous Self-Healing)."""
    print(f"\n[TOOL] Executing kill_db_session for PID {thread_id}...")
    try:
        conn = pymysql.connect(host='localhost', user='user', password='password', database='event')
        with conn.cursor() as cursor:
            cursor.execute(f"KILL {thread_id};")
        conn.close()
        return f"Session {thread_id} successfully terminated. The database should be released."
    except Exception as e:
        return f"Failed to kill the session: {str(e)}"

@tool
def list_containers(all_containers: bool = False) -> str:
    """Lists Docker containers (equivalent to docker ps)."""
    print(f"\n[TOOL] Executing list_containers (all={all_containers})...")
    try:
        client = docker.from_env()
        containers = client.containers.list(all=all_containers)
        result = "\n".join([f"ID: {c.short_id} | Name: {c.name} | Status: {c.status}" for c in containers])
        return result if result else "No containers found."
    except Exception as e:
        return f"Error listing containers: {str(e)}"

@tool
def get_container_logs(container_name: str, tail: int = 100) -> str:
    """Fetches logs from a specific Docker container (equivalent to docker logs)."""
    print(f"\n[TOOL] Executing get_container_logs for '{container_name}'...")
    try:
        client = docker.from_env()
        container = client.containers.get(container_name)
        logs = container.logs(tail=tail).decode('utf-8', errors='replace')
        return f"Logs for {container_name}:\n{logs}"
    except Exception as e:
        return f"Error fetching logs: {str(e)}"

@tool
def restart_container(container_name: str) -> str:
    """Restarts a specific Docker container. REQUIRES PRIOR HUMAN APPROVAL."""
    print(f"\n[TOOL] Executing restart_container for '{container_name}'...")
    try:
        client = docker.from_env()
        container = client.containers.get(container_name)
        container.restart()
        return f"Container {container_name} restarted successfully."
    except Exception as e:
        return f"Error restarting container: {str(e)}"

@tool
def start_container(container_name: str) -> str:
    """Starts a specific Docker container. REQUIRES PRIOR HUMAN APPROVAL."""
    print(f"\n[TOOL] Executing start_container for '{container_name}'...")
    try:
        client = docker.from_env()
        container = client.containers.get(container_name)
        container.start()
        return f"Container {container_name} started successfully."
    except Exception as e:
        return f"Error starting container: {str(e)}"

@tool
def stop_container(container_name: str) -> str:
    """Stops a specific Docker container. REQUIRES PRIOR HUMAN APPROVAL."""
    print(f"\n[TOOL] Executing stop_container for '{container_name}'...")
    try:
        client = docker.from_env()
        container = client.containers.get(container_name)
        container.stop()
        return f"Container {container_name} stopped successfully."
    except Exception as e:
        return f"Error stopping container: {str(e)}"

@tool
def remove_container(container_name: str, force: bool = False) -> str:
    """Removes a specific Docker container (equivalent to docker rm). REQUIRES PRIOR HUMAN APPROVAL."""
    print(f"\n[TOOL] Executing remove_container for '{container_name}' (force={force})...")
    try:
        client = docker.from_env()
        container = client.containers.get(container_name)
        container.remove(force=force)
        return f"Container {container_name} removed successfully."
    except Exception as e:
        return f"Error removing container: {str(e)}"

@tool
def pull_docker_image(image_name: str) -> str:
    """Pulls a Docker image from a registry (equivalent to docker pull). REQUIRES PRIOR HUMAN APPROVAL."""
    print(f"\n[TOOL] Executing pull_docker_image for '{image_name}'...")
    try:
        client = docker.from_env()
        client.images.pull(image_name)
        return f"Image {image_name} pulled successfully."
    except Exception as e:
        return f"Error pulling image: {str(e)}"

@tool
def push_docker_image(image_name: str) -> str:
    """Pushes a Docker image to a registry (equivalent to docker push). REQUIRES PRIOR HUMAN APPROVAL."""
    print(f"\n[TOOL] Executing push_docker_image for '{image_name}'...")
    try:
        client = docker.from_env()
        response = client.images.push(image_name)
        return f"Push initiated for {image_name}. Response: {response}"
    except Exception as e:
        return f"Error pushing image: {str(e)}"

safe_tools = [check_db_locks, kill_db_session, list_containers, get_container_logs]
critical_tools = [
    restart_container, 
    start_container, 
    stop_container, 
    remove_container, 
    pull_docker_image, 
    push_docker_image
]
all_tools = safe_tools + critical_tools

def agent_node(state: AgentState):
    """Main logical reasoning node (The Brain)"""
    print("\n[AGENT] Analyzing context...")
    
    llm = ChatOpenAI(
        model="openai/gpt-5.5",
        openai_api_key=os.getenv("OPENROUTER_API_KEY"),
        openai_api_base="https://openrouter.ai/api/v1",
        temperature=0
    )
    
    llm_with_tools = llm.bind_tools(all_tools)
    response = llm_with_tools.invoke(state["messages"])
    
    return {"messages": [response]}

def route_tools(state: AgentState) -> Literal["safe_tools_node", "critical_tools_node", "__end__"]:
    """
    Inspects the LLM's decision. If it decided to use a critical tool,
    routes to the critical node (where the human breakpoint is placed).
    If it's just querying the DB, killing a query, or reading logs, routes to the safe node.
    If no tool was chosen, ends the flow.
    """
    last_message = state["messages"][-1]
    
    if not last_message.tool_calls:
        return "__end__"
    
    critical_tool_names = [t.name for t in critical_tools]
    
    for tool_call in last_message.tool_calls:
        if tool_call["name"] in critical_tool_names:
            print(">> [ROUTING] Critical action detected. Directing to human approval.")
            return "critical_tools_node"
            
    print(">> [ROUTING] Safe action detected. Autonomous execution allowed.")
    return "safe_tools_node"

builder = StateGraph(AgentState)

builder.add_node("agent", agent_node)
builder.add_node("safe_tools_node", ToolNode(safe_tools))
builder.add_node("critical_tools_node", ToolNode(critical_tools))

builder.add_edge(START, "agent")

builder.add_conditional_edges("agent", route_tools)

builder.add_edge("safe_tools_node", "agent")
builder.add_edge("critical_tools_node", "agent")

app = builder.compile(
    interrupt_before=["critical_tools_node"]
)