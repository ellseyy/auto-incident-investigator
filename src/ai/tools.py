from pathlib import Path
import json

from langchain_core.tools import tool
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.repositories.runbook import RunbookRepository
from src.core.config import settings
from src.core.database import async_session

DATA_DIR = Path("data")
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001", google_api_key=settings.google_api_key)

@tool
def read_service_logs(service_name: str, lines: int = 50) -> str:
    """Read the last N lines of application logs for a microservice.
    Use this tool when you need to see detailed error messages, warnings,
    or stack traces that are not visible in the initial alert webhook.

    Args:
        service_name: Exact microservice name (e.g., 'payment-service', 'auth-service').
        lines: Number of recent log lines to return (default 50).
    """
    if lines <= 0:
        return "Parameter 'lines' must be greater than 0."

    log_file = DATA_DIR / "logs" / f"{service_name}.log"
    if not log_file.exists():
        return f"Log file not found for service '{service_name}'."

    content = log_file.read_text(encoding="utf-8").splitlines()
    return "\n".join(content[-lines:])

@tool
def check_service_health(service_name: str) -> str:
    """Check current health metrics and dependency statuses for a microservice.
    Use this tool to inspect CPU, memory, database connection pool usage,
    and whether downstream dependencies (postgres, redis, rabbitmq) are healthy.

    Args:
        service_name: Exact microservice name (e.g., 'payment-service', 'auth-service').
    """

    file = DATA_DIR / "mock" / "service_health.json"
    if not file.exists():
        return f"Health metrics not found for service '{service_name}'."

    data = json.loads(file.read_text(encoding="utf-8"))

    service_health = data.get(service_name)

    return json.dumps(service_health, indent=2, ensure_ascii=False)


@tool
def get_recent_deployments(service_name: str, count: int = 5) -> str:
    """Get the most recent deployments and code/config changes for a microservice.
    Use this tool to check if a recent release or commit could have caused the incident.

    Args:
        service_name: Exact microservice name (e.g., 'payment-service', 'auth-service').
        count: Maximum number of recent deployments to return (default 5).
    """

    if count <= 0:
        return "Parameter 'count' must be greater than 0."

    file = DATA_DIR / "mock" / "deployments.json"
    if not file.exists():
        return f"Deployment history not found for service '{service_name}'."

    data = json.loads(file.read_text(encoding="utf-8"))

    deployments = data.get(service_name)

    if not deployments:
        return f"No deployments found for service '{service_name}'."

    recent_deployments = deployments[:count]

    return json.dumps(recent_deployments, indent=2, ensure_ascii=False)


@tool
async def search_runbooks(query: str) -> str:
    """Search internal incident runbooks (markdown documentation) by error keywords.
    Use this tool after identifying the error or root cause to find the team's
    standard mitigation and action plan.

    Args:
        query: Search keywords describing the error or symptom (e.g., 'QueuePool timeout', 'RabbitMQ backlog').

    """

    if not query.strip(): 
        return "Query cannot be empty."
    
    query_vec = await embeddings.aembed_query(query)
    
    async with async_session() as session:
        repo=RunbookRepository(session)
        chunks = await repo.hybrid_search(query, query_vec, limit=3)
        
        if not chunks:
            return "No runbooks found.."
        else:
            return "\n\n---\n\n".join(f"### {source}\n{content}" for source, content in chunks)