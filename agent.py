import os
from typing import List, TypedDict, Annotated
from dotenv import load_dotenv

load_dotenv()

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END, MessagesState
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
import chromadb

# Configuration
CHROMA_HOST = os.getenv("CHROMA_HOST", "chroma")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", 8000))
COLLECTION_NAME = "repo_intel"

# 1. Setup Retriever
client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
embeddings = OpenAIEmbeddings()
vectorstore = Chroma(
    client=client,
    collection_name=COLLECTION_NAME,
    embedding_function=embeddings,
)
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

# 2. Define Tools
@tool
def search_code(query: str) -> str:
    """Search the codebase for relevant snippets based on a natural language query."""
    docs = retriever.invoke(query)
    
    formatted_docs = []
    for doc in docs:
        source = doc.metadata.get("source", "unknown")
        line = doc.metadata.get("start_line", "unknown")
        content_type = doc.metadata.get("content_type", "code")
        
        formatted_docs.append(
            f"--- FILE: {source} ({content_type} starting at line {line}) ---\n"
            f"{doc.page_content}\n"
        )
    
    return "\n".join(formatted_docs)

# 3. Define the Nodes
def call_model(state: MessagesState):
    """
    This node calls the LLM and decides if a tool is needed.
    Using MessagesState simplifies state management by handling message merging automatically.
    """
    model = ChatOpenAI(model="gpt-4o").bind_tools([search_code])
    response = model.invoke(state["messages"])
    return {"messages": [response]}

# 5. Build the Graph
tool_node = ToolNode([search_code])
memory = MemorySaver()

# MessagesState is a pre-built state that handles the 'messages' list with an 'add_messages' reducer.
workflow = StateGraph(MessagesState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)

workflow.set_entry_point("agent")

# Conditional edges: if the last message has tool calls, go to "tools", else END.
def should_continue(state: MessagesState):
    messages = state["messages"]
    last_message = messages[-1]
    if last_message.tool_calls:
        return "tools"
    return END

workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")

app = workflow.compile(checkpointer=memory)

if __name__ == "__main__":
    print("[*] Agentic Repo Intelligence is live. Ask a question about your code!")
    config = {"configurable": {"thread_id": "1"}}
    
    while True:
        user_input = input("\nUser: ")
        if user_input.lower() in ["exit", "quit"]:
            break
            
        # We use stream_mode="updates" and print only the content from the 'agent' node.
        for chunk in app.stream({"messages": [HumanMessage(content=user_input)]}, config, stream_mode="updates"):
            for node_name, data in chunk.items():
                if node_name == "agent":
                    msg = data["messages"][-1]
                    if msg.content:
                        print(f"\nAgent: {msg.content}")
                    if msg.tool_calls:
                        for tc in msg.tool_calls:
                            print(f"[*] Agent is using tool: {tc['name']}")
                elif node_name == "tools":
                    print(f"[*] Tool execution complete.")
