from langchain_core.messages import SystemMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import interrupt



from src.ai.schemas import TriageDecision
from src.core.config import settings
from src.ai.tools import search_runbooks, read_service_logs, check_service_health, get_recent_deployments


CHAT_MODEL = "gemini-3.5-flash-lite"
SYSTEM_PROMPT = "Ты автономный ИИ-дежурный. Когда приходит алерт об инциденте, не пытайся угадать причину из головы. Обязательно используй доступные инструменты: проверь логи сервиса, его здоровье/зависимости, недавние деплои и найди подходящий runbook. Когда соберёшь все факты — напиши чёткий отчёт: что сломалось, вероятная первопричина и конкретный план действий."
TRIAGE_PROMPT= "Ты фильтр алертов. Оцени, это реальный сбой в проде (should_investigate=True) или мелкий шум / staging (should_investigate=False)."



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

triage_llm=llm.with_structured_output(TriageDecision)


class IncidentState(MessagesState):
    should_investigate: bool 
    triage_severity: str
    triage_reason: str
    human_approved: bool 


async def triage_node(state: IncidentState) -> dict:
    triage_result = await triage_llm.ainvoke(
        [SystemMessage(content=TRIAGE_PROMPT)] + state["messages"]
    )

    if not triage_result.should_investigate:
        return {"messages": [AIMessage(content=f"Триаж: расследование не требуется. Причина: {triage_result.reason}")], "should_investigate": triage_result.should_investigate,"triage_severity": triage_result.severity, "triage_reason": triage_result.reason}
    return {"should_investigate": triage_result.should_investigate,"triage_severity": triage_result.severity, "triage_reason": triage_result.reason}



def route_after_triage(state: IncidentState) -> str:
    if state["should_investigate"]:
        return "agent"
    else:
        return END



async def ask_model(state: IncidentState)   -> dict:
    response = await llm_with_tools.ainvoke(
      [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    )
    return {"messages": [response]}

async def human_approval_node(state: IncidentState) -> dict:
    report_text=state["messages"][-1].text
    approved=interrupt({"report":report_text,"question":"Подтвердить действие?"})
    return {"human_approved": approved}





llm_with_tools = llm.bind_tools(tools)
tool_node = ToolNode(tools)




builder = StateGraph(IncidentState)
builder.add_node("triage", triage_node)
builder.add_node("agent", ask_model)
builder.add_node("tools", tool_node)
builder.add_node("human_approval", human_approval_node)



builder.add_edge(START, "triage")
builder.add_conditional_edges("triage", route_after_triage)
builder.add_conditional_edges("agent", tools_condition, 
    {
        "tools": "tools", 
        END: "human_approval"
    })
builder.add_edge("tools", "agent")
builder.add_edge("human_approval", END)




def get_incident_graph(checkpointer=None):
    return builder.compile(checkpointer=checkpointer)