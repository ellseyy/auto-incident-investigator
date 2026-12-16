from pathlib import Path
import json

from langchain_core.tools import tool

DATA_DIR = Path("data")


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
def search_runbooks(query: str) -> str:
    """Search internal incident runbooks (markdown documentation) by error keywords.
    Use this tool after identifying the error or root cause to find the team's
    standard mitigation and action plan.

    Args:
        query: Search keywords describing the error or symptom (e.g., 'QueuePool timeout', 'RabbitMQ backlog').

    """


    file = DATA_DIR / "docs"
    if not file.exists():
        return "Runbooks directory not found."

    words = query.lower().split()

    score = 0
    best_name = ""
    best_text = ""

    if not words:
        return "Query cannot be empty."

    for md_file in file.glob("*.md"):
        text = md_file.read_text(encoding="utf-8")
        current_score = sum(1 for w in words if w in text.lower())
        if current_score > score:
            score = current_score
            best_name = md_file.name
            best_text = text

    if score == 0:
        return f"No runbooks found matching query: '{query}'."

    return f"### {best_name}\n\n{best_text}"