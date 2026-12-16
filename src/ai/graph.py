from langchain_core.messages import SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from src.core.config import settings
from src.ai.tools import search_runbooks, read_service_logs, check_service_health, get_recent_deployments


CHAT_MODEL = "gemini-3.5-flash-lite"
SYSTEM_PROMPT = "Ты автономный ИИ-дежурный. Когда приходит алерт об инциденте, не пытайся угадать причину из головы. Обязательно используй доступные инструменты: проверь логи сервиса, его здоровье/зависимости, недавние деплои и найди подходящий runbook. Когда соберёшь все факты — напиши чёткий отчёт: что сломалось, вероятная первопричина и конкретный план действий."

tools=[
    search_runbooks,
    read_service_logs,
    check_service_health,
    get_recent_deployments,
]

llm = ChatGoogleGenerativeAI(
    model=CHAT_MODEL,
    api_key=settings.google_api_key,
)

async def ask_model(state: MessagesState)   -> dict:
    response = await llm_with_tools.ainvoke(
      [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    )
    return {"messages": [response]}


llm_with_tools = llm.bind_tools(tools)
tool_node = ToolNode(tools)




builder = StateGraph(MessagesState)
builder.add_node("agent", ask_model)
builder.add_node("tools", tool_node)



builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")
incident_graph = builder.compile()


