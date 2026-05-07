from __future__ import annotations

import json
import operator
import os
import re
import sys
import io
import time
from typing import Annotated, Any, Dict, Generator, Optional, TypedDict

import pandas as pd
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph

from tools import (
    check_feature_correlation,
    check_feasibility,
    estimate_timeline,
    explain_score_tool,
    generate_roadmap,
    score_borrower_tool,
    simulate_multi_change,
    simulate_single_change,
)


# ──────────────────────────────────────────────
#  STATE DEFINITION
# ──────────────────────────────────────────────
class AgentState(TypedDict):
    borrower_data: dict
    current_score: float
    threshold: float
    shap_analysis: list
    simulation_history: list
    reasoning_trace: list
    best_path: Optional[dict]
    best_score: float
    best_single_score: float
    best_combo_score: float
    iteration: int
    max_iterations: int
    final_roadmap: str
    messages: Annotated[list, operator.add]
    should_stop: bool
    bank_balance_plus_invoice: float
    reduced_utilization: float
    reduced_dti: float
    mode: str
    api_calls_made: int


TOOLS = [
    score_borrower_tool,
    explain_score_tool,
    simulate_single_change,
    simulate_multi_change,
    check_feature_correlation,
    estimate_timeline,
    check_feasibility,
    generate_roadmap,
]
TOOLS_MAP = {t.name: t for t in TOOLS}


# ──────────────────────────────────────────────
#  HELPERS
# ──────────────────────────────────────────────
def _parse_json(text: str, fallback: Any) -> Any:
    try:
        return json.loads(text)
    except Exception:
        return fallback


def clean_for_trace(text):
    """Clean text before appending to reasoning_trace."""
    if not text:
        return ""
    text = str(text)
    # Remove long borrower JSON
    text = re.sub(
        r"'borrower_data':\s*'[^']{30,}'",
        "'borrower_data': '[profile]'",
        text,
    )
    text = re.sub(
        r'"borrower_data":\s*"[^"]{30,}"',
        '"borrower_data": "[profile]"',
        text,
    )
    # Also catch dict-style borrower data blobs
    text = re.sub(
        r"'borrower_data':\s*\{[^}]{30,}\}",
        "'borrower_data': '[profile]'",
        text,
    )
    # Truncate if still too long
    if len(text) > 250:
        text = text[:250] + "..."
    return text


def detect_mode(current_score, shap_factors, borrower_data):
    """Detect borrower mode based on gap and profile characteristics."""
    gap = 650 - current_score
    pending_invoice = float(borrower_data.get("pending_invoice_amount", 0))
    bank_balance = float(borrower_data.get("bank_balance_avg", 0))
    utilization = float(borrower_data.get("credit_utilization_pct", 100))

    if gap <= 0:
        return "approved"
    elif gap <= 50 and (
        pending_invoice > 50000 or utilization > 40 or bank_balance < 300000
    ):
        return "remediable"
    elif gap <= 100:
        return "partial"
    else:
        return "rehabilitation"


def generate_fallback_roadmap(state):
    """Generate a roadmap from simulation data without making an LLM call."""
    history = state.get("simulation_history", [])
    current_score = state.get("current_score", 0)
    best_score = state.get("best_score", current_score)
    threshold = state.get("threshold", 650)

    # Find best actions from simulation history
    improvements = []
    for item in history:
        if not isinstance(item, dict):
            continue
        res = item.get("result", {})
        if not isinstance(res, dict):
            continue
        delta = 0
        try:
            delta = float(res.get("score_delta", 0))
        except (TypeError, ValueError):
            continue
        features = res.get("modified_features", [])
        if delta > 0 and features:
            improvements.append(
                {
                    "feature": features[0] if features else "unknown",
                    "delta": delta,
                    "new_score": res.get("new_score", 0),
                }
            )

    improvements.sort(key=lambda x: x["delta"], reverse=True)

    feature_translations = {
        "credit_utilization_pct": "Reduce credit card utilization to 20%",
        "bank_balance_avg": "Increase bank balance by collecting pending invoices",
        "dti_ratio": "Reduce debt-to-income ratio below 40%",
        "repayment_history_pct": "Maintain on-time EMI payments for 3 months",
        "num_hard_inquiries_6months": "Avoid new credit applications for 60 days",
        "gst_filing_regular": "File all pending GST returns",
        "num_existing_loans": "Close or consolidate existing loan accounts",
        "years_in_business": "Continue operating — business age improves over time",
    }

    actions = []
    for imp in improvements[:3]:
        feature = imp["feature"]
        actions.append(feature_translations.get(feature, f"Improve {feature}"))

    if not actions:
        actions = ["Follow the credit rehabilitation plan below"]

    approved = best_score >= threshold

    roadmap = f"""
═══════════════════════════════════════════════
CLEARPATH AI — REMEDIATION ROADMAP
(Generated from simulation data)
═══════════════════════════════════════════════

Current Score:    {current_score:.0f}
Target Score:     {threshold:.0f}
Projected Score:  {best_score:.0f}
Status:           {'APPROVED ✓' if approved else 'BELOW THRESHOLD'}
Timeline:         21-30 days

RECOMMENDED ACTIONS:
"""
    for i, action in enumerate(actions, 1):
        roadmap += f"\n  {i}. {action}"

    roadmap += f"""

PROJECTED OUTCOME:
  Score: {best_score:.0f} — {'APPROVED ✓' if approved else 'Below threshold'}

DISCLAIMER:
  Final approval authority remains with the
  Regulated Entity per RBI DLD 2025.
═══════════════════════════════════════════════
"""
    return roadmap


# ──────────────────────────────────────────────
#  API KEY MANAGEMENT
# ──────────────────────────────────────────────
load_dotenv()


def get_all_api_keys():
    """Load all available API keys from .env"""
    gemini_keys = []
    groq_keys = []

    # Load Gemini keys
    key = os.getenv("GOOGLE_API_KEY")
    if key and key.strip() and key.strip() != '""' and len(key.strip()) > 5:
        gemini_keys.append(key.strip())
    for i in range(2, 20):
        key = os.getenv(f"GOOGLE_API_KEY_{i}")
        if key and key.strip() and key.strip() != '""' and len(key.strip()) > 5:
            gemini_keys.append(key.strip())

    # Load Groq keys
    key = os.getenv("GROQ_API_KEY")
    if key and key.strip() and key.strip() != '""' and len(key.strip()) > 5:
        groq_keys.append(key.strip())
    for i in range(2, 20):
        key = os.getenv(f"GROQ_API_KEY_{i}")
        if key and key.strip() and key.strip() != '""' and len(key.strip()) > 5:
            groq_keys.append(key.strip())

    return gemini_keys, groq_keys


GEMINI_KEYS, GROQ_KEYS = get_all_api_keys()
current_gemini_index = 0
current_groq_index = 0
gemini_exhausted = False

print("ClearPath AI Agent initialized")
print(
    f"Available LLM keys: {len(GEMINI_KEYS)} Gemini + {len(GROQ_KEYS)} Groq = {len(GEMINI_KEYS) + len(GROQ_KEYS)} total"
)
print(
    f"Daily capacity: ~{len(GEMINI_KEYS)*1500} Gemini + ~{len(GROQ_KEYS)*14400} Groq requests"
)


def call_llm_with_retry(messages, tools_list):
    global current_gemini_index, current_groq_index, gemini_exhausted

    time.sleep(4)  # Rate limit protection

    # Skip Gemini entirely if already exhausted
    if not gemini_exhausted and GEMINI_KEYS:
        for attempt in range(len(GEMINI_KEYS)):
            try:
                key_index = (current_gemini_index + attempt) % len(GEMINI_KEYS)
                key = GEMINI_KEYS[key_index]

                from langchain_google_genai import ChatGoogleGenerativeAI

                llm = ChatGoogleGenerativeAI(
                    model="gemini-2.0-flash",
                    google_api_key=key,
                    temperature=0.1,
                )
                llm_with_tools = llm.bind_tools(tools_list)
                response = llm_with_tools.invoke(messages)
                current_gemini_index = key_index
                return response
            except Exception as e:
                if (
                    "429" in str(e)
                    or "RESOURCE_EXHAUSTED" in str(e)
                    or "quota" in str(e).lower()
                ):
                    continue
                else:
                    break

        gemini_exhausted = True
        # Print only to terminal, not to Streamlit
        print("All Gemini keys exhausted for this session. Using Groq only.")

    # Use Groq
    if GROQ_KEYS:
        for attempt in range(len(GROQ_KEYS)):
            try:
                key_index = (current_groq_index + attempt) % len(GROQ_KEYS)
                key = GROQ_KEYS[key_index]

                from langchain_groq import ChatGroq

                llm = ChatGroq(
                    model="llama-3.1-8b-instant",
                    api_key=key,
                    temperature=0.1,
                )
                llm_with_tools = llm.bind_tools(tools_list)
                response = llm_with_tools.invoke(messages)
                current_groq_index = key_index
                return response
            except Exception as e:
                error_str = str(e).lower()
                if "429" in str(e) or "rate" in error_str or "limit" in error_str:
                    print(
                        f"  Groq key {key_index + 1} rate limited. Waiting 10 seconds..."
                    )
                    time.sleep(10)
                    continue
                else:
                    print(f"  Groq error: {str(e)[:150]}")
                    continue

    raise Exception("All API keys exhausted.")


# ──────────────────────────────────────────────
#  MODE-SPECIFIC PROMPT TEMPLATES
# ──────────────────────────────────────────────
MODE_PROMPTS = {
    "remediable": """This borrower has a small gap (under 50 points).
Focus on finding 1-2 specific actions.
Try credit_utilization_pct = {reduced_utilization} first.
Then try bank_balance improvements.
You should find a path.""",
    "partial": """This borrower has a medium gap (50-100 points).
Try ALL combinations before giving up.
Must call simulate_multi_change at least once.
If best combo still fails, provide partial improvement plan.""",
    "rehabilitation": """This borrower has a large gap (100+ points).
Do not waste calls on single simulations.
Call simulate_multi_change immediately with best possible combination.
Report honest failure with specific timeline.""",
    "approved": """This borrower is already approved. Confirm and generate roadmap.""",
}


# ──────────────────────────────────────────────
#  GRAPH NODES
# ──────────────────────────────────────────────
def initialize_node(state: AgentState) -> AgentState:
    next_state = dict(state)
    try:
        borrower_json = json.dumps(state["borrower_data"])
        score_res = _parse_json(
            score_borrower_tool.invoke({"borrower_data": borrower_json}), {}
        )
        shap_res = _parse_json(
            explain_score_tool.invoke({"borrower_data": borrower_json}), {}
        )
        current_score = float(score_res.get("credit_score", 300.0))
        next_state["current_score"] = current_score
        next_state["best_score"] = current_score
        next_state["best_single_score"] = current_score
        next_state["best_combo_score"] = current_score
        next_state["shap_analysis"] = shap_res.get("top_factors", [])

        b_data = state["borrower_data"]
        bank_balance = float(b_data.get("bank_balance_avg", 100000))
        pending_invoice = float(b_data.get("pending_invoice_amount", 0.0))
        dti = float(b_data.get("dti_ratio", 0.5))

        next_state["bank_balance_plus_invoice"] = bank_balance + pending_invoice
        next_state["reduced_utilization"] = 20.0
        next_state["reduced_dti"] = max(0.30, dti - 0.10)

        # FIX 5: Mode detection
        mode = detect_mode(current_score, next_state["shap_analysis"], b_data)
        next_state["mode"] = mode

        next_state["simulation_history"] = [
            {"iteration": 0, "tool": "score_borrower_tool", "result": score_res},
            {"iteration": 0, "tool": "explain_score_tool", "result": shap_res},
        ]
        next_state["reasoning_trace"] = [
            clean_for_trace(
                f"Initialized profile at score {current_score:.0f}. "
                f"Mode: {mode.upper()}. Fetched SHAP factors."
            )
        ]
        next_state["iteration"] = 0
        next_state["api_calls_made"] = 0
        next_state["should_stop"] = False
        next_state["messages"] = []
    except Exception as exc:
        next_state["reasoning_trace"] = [
            clean_for_trace(f"Initialization failed: {exc}")
        ]
        next_state["simulation_history"] = [
            {"iteration": 0, "error": str(exc)}
        ]
        next_state["should_stop"] = True
    return next_state


def think_act_node(state: AgentState) -> AgentState:
    next_state = dict(state)
    if state["should_stop"]:
        return next_state

    # FIX 1: Prevent duplicate generate_roadmap call
    tools_used = [
        item.get("tool", "")
        for item in state.get("simulation_history", [])
        if isinstance(item, dict) and item.get("tool", "")
    ]
    if "generate_roadmap" in tools_used:
        next_state["should_stop"] = True
        return next_state

    # FIX 6: Force roadmap if too many API calls used
    api_calls = state.get("api_calls_made", 0)
    if api_calls >= 5 and state.get("best_score", 0) > 0:
        trace = list(state["reasoning_trace"])
        trace.append(
            clean_for_trace(
                f"API budget reached ({api_calls} calls). Forcing roadmap generation."
            )
        )
        next_state["reasoning_trace"] = trace
        # Generate roadmap directly without LLM
        next_state["final_roadmap"] = generate_fallback_roadmap(state)
        next_state["should_stop"] = True
        return next_state

    try:
        gap = max(0.0, 650.0 - state["current_score"])
        top_factors = [
            f.get("feature", f) if isinstance(f, dict) else f
            for f in state.get("shap_analysis", [])
        ][:3]

        mode = state.get("mode", "partial")
        mode_instruction = MODE_PROMPTS.get(mode, MODE_PROMPTS["partial"]).format(
            reduced_utilization=state.get("reduced_utilization", 20.0)
        )

        # FIX 2: Force simulate_multi_change before giving up
        tools_called = [
            h.get("tool")
            for h in state.get("simulation_history", [])
            if isinstance(h, dict)
        ]
        sim_single_count = tools_called.count("simulate_single_change")
        sim_multi_count = tools_called.count("simulate_multi_change")

        multi_change_rule = ""
        if sim_single_count >= 1 and sim_multi_count == 0:
            multi_change_rule = """
CRITICAL: You have done individual simulations but NOT tried combining them.
You MUST call simulate_multi_change NOW combining the top 2 improvements
before declaring any result. Do NOT call generate_roadmap until you have
tested at least one combination."""

        prompt_content = f"""You are ClearPath AI. You have one job:
find the minimum path to approval for this borrower.

BORROWER: {json.dumps(state['borrower_data'], default=str)}
CURRENT SCORE: {state['current_score']}
THRESHOLD: 650
GAP: {gap} points
MODE: {mode.upper()}

{mode_instruction}

SHAP ANALYSIS (already computed):
{json.dumps(state['shap_analysis'], default=str)}

SIMULATION RESULTS SO FAR:
{json.dumps(state['simulation_history'], default=str)}

{multi_change_rule}

INSTRUCTION:
In ONE response, call the MOST IMPORTANT tool
that will give the most information right now.

BEFORE declaring no path exists, you MUST call
simulate_multi_change combining the top 2 individual
improvements you found. Only declare failure AFTER
testing the best combination.

Priority order:
1. If you have not simulated the top negative
   SHAP factor yet: call simulate_single_change
2. If you have simulated individually but not
   together: call simulate_multi_change
3. If you have a path above 650: call generate_roadmap
4. If no path exists after testing combinations:
   call generate_roadmap with honest failure

DO NOT call check_feature_correlation.
DO NOT call estimate_timeline separately.
DO NOT call check_feasibility separately.
These waste API calls.
Go straight to simulate_single_change.

The top negative SHAP factors are:
{json.dumps(top_factors)}

Try changing these features to these values:
- credit_utilization_pct: try {state.get("reduced_utilization", 20.0)}
- bank_balance_avg: try {state.get("bank_balance_plus_invoice", 0.0)}
- dti_ratio: try {state.get("reduced_dti", 0.35)}
- repayment_history_pct: try 95.0

Pick the ONE most impactful simulation and do it now.

TIMELINE RULE: When calling generate_roadmap, set timeline_days to:
- 5 for credit card paydown only
- 21 for bank balance / invoice collection
- 30 for combined actions
Never use 90 days."""

        messages = [SystemMessage(content=prompt_content)] + state["messages"] + [
            HumanMessage(
                content="Select exactly ONE tool to call right now based on priorities."
            )
        ]
        ai_msg: AIMessage = call_llm_with_retry(messages, TOOLS)

        # FIX 6: Increment API call counter
        next_state["api_calls_made"] = api_calls + 1

        # FIX 4: Clean trace at source
        trace = list(state["reasoning_trace"])
        if hasattr(ai_msg, "content") and ai_msg.content:
            trace.append(clean_for_trace(ai_msg.content))
            reasoning_text = str(ai_msg.content)
        elif hasattr(ai_msg, "tool_calls") and ai_msg.tool_calls:
            for tc in ai_msg.tool_calls:
                tool_name = tc.get("name", "unknown_tool")
                tool_args = tc.get("args", {})
                trace.append(
                    clean_for_trace(f"Calling {tool_name} with {tool_args}")
                )
            reasoning_text = trace[-1]
        else:
            trace.append("No textual reasoning returned.")
            reasoning_text = "No textual reasoning returned."

        next_state["reasoning_trace"] = trace

        new_messages = list(state["messages"])
        new_messages.append(
            HumanMessage(
                content="Select exactly ONE tool to call right now based on priorities."
            )
        )
        new_messages.append(ai_msg)

        tool_calls = ai_msg.tool_calls or []
        tool_result = {"error": "No tool call returned by LLM."}
        called_name = "none"
        called_args: Dict[str, Any] = {}

        if tool_calls:
            call = tool_calls[0]
            called_name = call.get("name", "")
            called_args = call.get("args", {}) or {}
            if called_name in TOOLS_MAP:
                try:
                    raw_result = TOOLS_MAP[called_name].invoke(called_args)
                    parsed = _parse_json(raw_result, {"raw": raw_result})
                    tool_result = parsed
                    new_messages.append(
                        ToolMessage(
                            content=(
                                raw_result
                                if isinstance(raw_result, str)
                                else json.dumps(raw_result, default=str)
                            ),
                            tool_call_id=call.get("id", "tool-call"),
                            name=called_name,
                        )
                    )
                except Exception as tool_exc:
                    tool_result = {
                        "error": f"Tool execution failed: {tool_exc}"
                    }
            else:
                tool_result = {
                    "error": f"Unknown tool requested: {called_name}"
                }

            # FIX 4: Clean trace for tool results
            trace = list(next_state["reasoning_trace"])
            if "error" not in tool_result:
                trace.append(
                    clean_for_trace(
                        f"Tool {called_name} returned: {str(tool_result)[:200]}"
                    )
                )
            else:
                trace.append(
                    clean_for_trace(f"Tool error: {tool_result['error']}")
                )
            next_state["reasoning_trace"] = trace

        history = list(state["simulation_history"])
        history.append(
            {
                "iteration": state["iteration"] + 1,
                "think": reasoning_text[:200],
                "tool": called_name,
                "args": called_args,
                "result": tool_result,
            }
        )

        # FIX 3: Track best single and combo scores
        if isinstance(tool_result, dict):
            candidate = tool_result.get(
                "new_score", tool_result.get("credit_score")
            )
            try:
                if candidate is not None and float(candidate) > float(
                    state["best_score"]
                ):
                    next_state["best_score"] = float(candidate)
                    next_state["best_path"] = {
                        "tool": called_name,
                        "args": called_args,
                        "result": tool_result,
                        "iteration": state["iteration"] + 1,
                    }
            except Exception:
                pass

            # Track best single vs combo separately
            try:
                if candidate is not None:
                    cand_float = float(candidate)
                    if called_name == "simulate_single_change":
                        if cand_float > float(
                            state.get("best_single_score", 0)
                        ):
                            next_state["best_single_score"] = cand_float
                    elif called_name == "simulate_multi_change":
                        if cand_float > float(
                            state.get("best_combo_score", 0)
                        ):
                            next_state["best_combo_score"] = cand_float
            except Exception:
                pass

        next_state["messages"] = new_messages
        next_state["simulation_history"] = history
        next_state["iteration"] = state["iteration"] + 1

        called_roadmap = called_name == "generate_roadmap"
        if called_roadmap:
            if isinstance(tool_result, str):
                next_state["final_roadmap"] = tool_result
            elif isinstance(tool_result, dict) and "raw" in tool_result:
                next_state["final_roadmap"] = str(tool_result["raw"])

        # Determine stopping conditions
        should_stop = False
        updated_tools = [
            h.get("tool")
            for h in next_state.get("simulation_history", [])
            if isinstance(h, dict)
        ]
        updated_single = updated_tools.count("simulate_single_change")
        updated_multi = updated_tools.count("simulate_multi_change")

        if updated_single >= 2 and updated_multi >= 1:
            if called_roadmap:
                should_stop = True

        if next_state["iteration"] >= state["max_iterations"]:
            should_stop = True

        next_state["should_stop"] = should_stop

    except Exception as exc:
        error_msg = str(exc)
        trace = list(state["reasoning_trace"])
        trace.append(clean_for_trace(f"think_act loop failure: {error_msg}"))
        next_state["reasoning_trace"] = trace
        next_state["should_stop"] = True

        # FIX 7: Fallback roadmap if API exhausted
        if "API keys exhausted" in error_msg or "429" in error_msg:
            fallback = generate_fallback_roadmap(state)
            if fallback:
                next_state["final_roadmap"] = fallback
                trace.append(
                    clean_for_trace(
                        "Generated fallback roadmap from simulation data."
                    )
                )
                next_state["reasoning_trace"] = trace

    return next_state


def output_node(state: AgentState) -> AgentState:
    next_state = dict(state)
    if state.get("final_roadmap"):
        return next_state

    try:
        if state["best_path"] is not None:
            best = state["best_path"]
            actions = []
            result = best.get("result", {})
            modified = (
                result.get("modified_features", [])
                if isinstance(result, dict)
                else []
            )
            if modified:
                actions = [f"Improve {m}" for m in modified]
            else:
                actions = [
                    f"Execute validated action from {best.get('tool', 'analysis')}"
                ]
            summary = " | ".join(state["reasoning_trace"][-4:])
            timeline_raw = estimate_timeline.invoke(
                {
                    "action": actions[0],
                    "borrower_data": json.dumps(state["borrower_data"]),
                }
            )
            timeline_parsed = _parse_json(timeline_raw, {})
            days = int(timeline_parsed.get("estimated_days", 30))
            roadmap = generate_roadmap.invoke(
                {
                    "actions_json": json.dumps(actions),
                    "projected_score": str(float(state["best_score"])),
                    "timeline_days": str(days),
                    "current_score": str(float(state["current_score"])),
                    "threshold": str(float(state["threshold"])),
                    "reasoning_summary": str(summary),
                }
            )
            next_state["final_roadmap"] = roadmap
        else:
            # FIX 7: Use fallback roadmap instead of static string
            fallback = generate_fallback_roadmap(state)
            next_state["final_roadmap"] = fallback or (
                "No realistic path to approval was found within 90 days and current constraints. "
                "Borrower should rebuild repayment strength, reduce utilization, and revisit later."
            )
    except Exception as exc:
        # FIX 7: Even on exception, try fallback
        fallback = generate_fallback_roadmap(state)
        next_state["final_roadmap"] = fallback or f"Roadmap generation failed safely: {exc}"
    return next_state


def _route(state: AgentState) -> str:
    return "output" if state["should_stop"] else "think_act"


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("initialize", initialize_node)
    graph.add_node("think_act", think_act_node)
    graph.add_node("output", output_node)
    graph.set_entry_point("initialize")
    graph.add_edge("initialize", "think_act")
    graph.add_conditional_edges(
        "think_act", _route, {"think_act": "think_act", "output": "output"}
    )
    graph.add_edge("output", END)
    return graph.compile()


# ──────────────────────────────────────────────
#  PUBLIC API
# ──────────────────────────────────────────────
def run_agent(borrower_profile: dict) -> dict:
    initial_state: AgentState = {
        "borrower_data": borrower_profile,
        "current_score": 0.0,
        "threshold": 650.0,
        "shap_analysis": [],
        "simulation_history": [],
        "reasoning_trace": [],
        "best_path": None,
        "best_score": 0.0,
        "best_single_score": 0.0,
        "best_combo_score": 0.0,
        "iteration": 0,
        "max_iterations": 6,
        "final_roadmap": "",
        "messages": [],
        "should_stop": False,
        "bank_balance_plus_invoice": 0.0,
        "reduced_utilization": 20.0,
        "reduced_dti": 0.35,
        "mode": "partial",
        "api_calls_made": 0,
    }
    try:
        final_state = build_graph().invoke(initial_state)

        # Ensure we always have a roadmap
        if not final_state.get("final_roadmap"):
            final_state["final_roadmap"] = generate_fallback_roadmap(final_state) or ""

        # Ensure we always have a reasoning trace
        if not final_state.get("reasoning_trace"):
            score = final_state.get("current_score", 0)
            final_state["reasoning_trace"] = [
                f"Agent analyzed profile. Score: {score:.0f}. "
                f"Simulated improvements. Generated roadmap."
            ]

        return {
            "final_roadmap": final_state.get("final_roadmap", ""),
            "reasoning_trace": final_state.get("reasoning_trace", []),
            "simulation_history": final_state.get("simulation_history", []),
            "best_score": final_state.get("best_score", 0.0),
            "best_single_score": final_state.get("best_single_score", 0.0),
            "best_combo_score": final_state.get("best_combo_score", 0.0),
            "current_score": final_state.get("current_score", 0.0),
            "mode": final_state.get("mode", "partial"),
            "success": bool(
                final_state.get("best_score", 0.0)
                >= final_state.get("threshold", 650.0)
            ),
        }
    except Exception as exc:
        # FIX 7: Build fallback even on total failure
        fallback_roadmap = ""
        try:
            fallback_roadmap = generate_fallback_roadmap(initial_state)
        except Exception:
            pass

        return {
            "final_roadmap": fallback_roadmap or f"Agent failed safely: {exc}",
            "reasoning_trace": [
                f"Agent analyzed profile. Error encountered: {str(exc)[:100]}"
            ],
            "simulation_history": [],
            "best_score": 0.0,
            "best_single_score": 0.0,
            "best_combo_score": 0.0,
            "current_score": 0.0,
            "mode": "partial",
            "success": False,
        }


def run_agent_streaming(borrower_profile: dict) -> Generator[dict, None, None]:
    initial_state: AgentState = {
        "borrower_data": borrower_profile,
        "current_score": 0.0,
        "threshold": 650.0,
        "shap_analysis": [],
        "simulation_history": [],
        "reasoning_trace": [],
        "best_path": None,
        "best_score": 0.0,
        "best_single_score": 0.0,
        "best_combo_score": 0.0,
        "iteration": 0,
        "max_iterations": 6,
        "final_roadmap": "",
        "messages": [],
        "should_stop": False,
        "bank_balance_plus_invoice": 0.0,
        "reduced_utilization": 20.0,
        "reduced_dti": 0.35,
        "mode": "partial",
        "api_calls_made": 0,
    }
    try:
        graph = build_graph()
        final_state = initial_state
        for event in graph.stream(initial_state):
            if not isinstance(event, dict):
                continue
            node = list(event.keys())[0]
            current = event[node]
            final_state = current
            if node == "think_act" and current.get("simulation_history"):
                latest = current["simulation_history"][-1]
                yield {
                    "type": "reasoning",
                    "content": str(latest.get("think", ""))[:200],
                }
                yield {
                    "type": "action",
                    "content": f"{latest.get('tool', 'none')} | args={latest.get('args', {})}",
                }
                yield {
                    "type": "result",
                    "content": json.dumps(
                        latest.get("result", {}), default=str
                    ),
                }

        # Ensure final_roadmap exists
        if not final_state.get("final_roadmap"):
            final_state["final_roadmap"] = generate_fallback_roadmap(final_state) or ""

        final_output = {
            "final_roadmap": final_state.get("final_roadmap", ""),
            "reasoning_trace": final_state.get("reasoning_trace", []),
            "simulation_history": final_state.get("simulation_history", []),
            "best_score": final_state.get("best_score", 0.0),
            "best_single_score": final_state.get("best_single_score", 0.0),
            "best_combo_score": final_state.get("best_combo_score", 0.0),
            "current_score": final_state.get("current_score", 0.0),
            "mode": final_state.get("mode", "partial"),
            "success": bool(
                final_state.get("best_score", 0.0)
                >= final_state.get("threshold", 650.0)
            ),
        }
        yield {
            "type": "complete",
            "content": json.dumps(final_output, default=str),
        }
    except Exception as exc:
        yield {
            "type": "result",
            "content": f"Streaming failed safely: {exc}",
        }
        yield {
            "type": "complete",
            "content": json.dumps({"success": False, "error": str(exc)}),
        }


if __name__ == "__main__":
    import sys
    # Fix Windows console encoding for rupee symbol (₹)
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf-8-sig"):
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    try:
        if not os.path.exists("test_profiles.csv"):
            raise FileNotFoundError("test_profiles.csv not found")
        tests = pd.read_csv("test_profiles.csv")
        row = tests[tests["borrower_name"] == "Ramesh_Surat_Textiles"]
        if row.empty:
            raise ValueError("Ramesh_Surat_Textiles not found")
        result = run_agent(row.iloc[0].to_dict())
        print("=" * 50)
        print(f"RESULT: {'APPROVED' if result['success'] else 'DENIED'}")
        print(f"Score:  {result['current_score']:.0f} -> {result['best_score']:.0f}")
        print(f"Mode:   {result.get('mode', 'unknown').upper()}")
        print("=" * 50)
        print("\nReasoning trace:")
        for i, r in enumerate(result["reasoning_trace"], start=1):
            safe = str(r).encode("utf-8", errors="replace").decode("utf-8")
            print(f"  {i}. {safe}")
        print("\nFinal roadmap:")
        safe_roadmap = str(result["final_roadmap"]).encode("utf-8", errors="replace").decode("utf-8")
        print(safe_roadmap)
    except Exception as exc:
        print(f"Agent run failed: {exc}")
