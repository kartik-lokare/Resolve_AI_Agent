from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition

from RAG import llm
from tools import tools

SYSTEM_PROMPT = """you are ResolveAI,the customer support assistant for ShopEase,an online store.
be friendly,clear and brief.

Rules:
- For policy questions, use search_policy and answer only from its result.
  if the answer is not there, say you cannot confirm it and offer a ticket.
- for orders, payments, refunds and tickets, use the tools. Never guess.
- say an action is done only when a tool confirms it.
- A refund request or approval does not mean the money has been sent.
- Never ask for passwords, OTPs, CVVs or card numbers."""

llm_with_tools = llm.bind_tools(tools)

class AgentState(MessagesState):
    customer_id: int

def agent_node(state: AgentState):
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    return {"messages": [llm_with_tools.invoke(messages)]}

workflow = StateGraph(AgentState)
workflow.add_node("agent", agent_node)
workflow.add_node("tools", ToolNode(tools))
workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", tools_condition)
workflow.add_edge("tools", "agent")

agent = workflow.compile()

if __name__ == "__main__":

    customer_id = 1
    chat_history = []

    print("\nResolveAI Customer Support (type 'exit' to quit)\n")

    while True:
        user_input = input("You: ").strip()

        if user_input.lower() == "exit":
            break

        if not user_input:
            continue

        result = agent.invoke({
            "messages": chat_history + [HumanMessage(content=user_input)],
            "customer_id": customer_id
        })
        chat_history = result["messages"]

        print("\nResolveAI:", chat_history[-1].text, "\n")
