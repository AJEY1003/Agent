import os
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.mongodb import MongoDBSaver
from pymongo import MongoClient
from state import GraphState
from agents.extractor import extract_invoice_data
from agents.matcher import match_invoice_to_po
from agents.policy_checker import validate_policies
from agents.policy_rag import evaluate_unstructured_policies
from agents.decision import make_decision
from dotenv import load_dotenv
import certifi

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
mongo_client = MongoClient(MONGODB_URI, tlsCAFile=certifi.where())

def extract_node(state: GraphState):
    trace = state.get("agent_trace", [])
    trace.append("Extraction Agent started")
    extracted = extract_invoice_data(state["raw_input"])
    trace.append("Extraction Agent completed")
    return {"extracted_invoice": extracted, "agent_trace": trace}

def match_node(state: GraphState):
    trace = state.get("agent_trace", [])
    trace.append("PO Matching Agent started")
    match_res = match_invoice_to_po(state["extracted_invoice"])
    trace.append("PO Matching Agent completed")
    return {"po_match_result": match_res, "agent_trace": trace}

def policy_node(state: GraphState):
    trace = state.get("agent_trace", [])
    trace.append("Policy Validation Agent started")
    pol_res = validate_policies(state["extracted_invoice"], state["po_match_result"])
    trace.append("Policy Validation Agent completed")
    return {"policy_result": pol_res, "agent_trace": trace}

def policy_rag_node(state: GraphState):
    trace = state.get("agent_trace", [])
    trace.append("RAG Policy Agent started")
    rag_res = evaluate_unstructured_policies(state["extracted_invoice"])
    trace.append("RAG Policy Agent completed")
    return {"rag_policy_result": rag_res, "agent_trace": trace}

def decision_node(state: GraphState):
    trace = state.get("agent_trace", [])
    trace.append("Decision Agent started")
    dec_res = make_decision(state["extracted_invoice"], state["po_match_result"], state["policy_result"], state.get("rag_policy_result"))
    trace.append(f"Decision Agent completed with outcome: {dec_res.decision}")
    return {"decision_result": dec_res, "agent_trace": trace}

def route_decision(state: GraphState) -> str:
    decision = state["decision_result"].decision
    if decision == "HUMAN_REVIEW":
        return "human_review_node"
    return END

def human_review_node(state: GraphState):
    # This node executes only AFTER the interrupt is resumed with a human decision.
    trace = state.get("agent_trace", [])
    h_decision = state.get("human_decision", "UNKNOWN")
    trace.append(f"Human reviewer made decision: {h_decision}")
    return {"agent_trace": trace}

# 1. Initialize Graph
builder = StateGraph(GraphState)

# 2. Add Nodes
builder.add_node("extract", extract_node)
builder.add_node("match_po", match_node)
builder.add_node("validate_policy", policy_node)
builder.add_node("validate_policy_rag", policy_rag_node)
builder.add_node("make_decision", decision_node)
builder.add_node("human_review_node", human_review_node)

# 3. Add Edges (Linear execution up to decision)
builder.add_edge(START, "extract")
builder.add_edge("extract", "match_po")
builder.add_edge("match_po", "validate_policy")
builder.add_edge("validate_policy", "validate_policy_rag")
builder.add_edge("validate_policy_rag", "make_decision")

# 4. Add Conditional Edges based on decision output
builder.add_conditional_edges("make_decision", route_decision, {
    "human_review_node": "human_review_node",
    END: END
})

# 5. Connect human review to END
builder.add_edge("human_review_node", END)

# 6. Initialize persistent MongoDBSaver checkpointer
# We store checkpoints in a specific DB/collection. By default, MongoDBSaver will create its own.
memory = MongoDBSaver(mongo_client, db_name="multiagent_invoice_system")

# 7. Compile Graph with interruption
# The workflow will pause just before executing `human_review_node`.
workflow = builder.compile(checkpointer=memory, interrupt_before=["human_review_node"])
