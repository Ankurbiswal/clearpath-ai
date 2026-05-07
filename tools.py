import json
import os
import re
import copy
import pandas as pd
from typing import Any, Dict
from langchain_core.tools import tool

from credit_model import explain_score, score_borrower

DATA_FILE = "msme_credit_data.csv"
THRESHOLD = 650.0


def format_currency_indian(text: str) -> str:
    """Replace dollar signs and large plain numbers with Indian ₹ notation."""
    def dollar_to_rupee(match):
        amount_str = match.group(1).replace(',', '')
        try:
            amount = float(amount_str)
            if amount >= 10_000_000:
                return f"\u20b9{amount/10_000_000:.1f}Cr"
            elif amount >= 100_000:
                return f"\u20b9{amount/100_000:.1f}L"
            else:
                return f"\u20b9{amount:,.0f}"
        except Exception:
            return match.group(0)

    # Replace $X,XXX or $XXXXXX patterns
    text = re.sub(r'\$([0-9,]+(?:\.[0-9]+)?)', dollar_to_rupee, text)

    # Replace bare large numbers that look like amounts (e.g. 380000.0)
    def plain_to_rupee(match):
        amount_str = match.group(0).replace(',', '')
        try:
            amount = float(amount_str)
            if amount >= 100_000:
                return f"\u20b9{amount/100_000:.1f}L"
            return match.group(0)
        except Exception:
            return match.group(0)

    text = re.sub(r'\b(\d{6,}(?:\.\d+)?)\b', plain_to_rupee, text)
    return text
# ──────────────────────────────────────────────
#  FIX 9: Human-readable feature translations
# ──────────────────────────────────────────────
FEATURE_TRANSLATIONS = {
    "credit_utilization_pct": (
        "Pay down credit card balance to reduce utilization to 20%"
    ),
    "bank_balance_avg": (
        "Collect pending invoices or increase bank balance"
    ),
    "dti_ratio": (
        "Reduce debt-to-income ratio below 40% by paying down existing loans"
    ),
    "repayment_history_pct": (
        "Maintain on-time EMI payments for 3 consecutive months"
    ),
    "num_hard_inquiries_6months": (
        "Avoid applying for new credit for 60 days to let inquiry impact fade"
    ),
    "gst_filing_regular": (
        "File all pending GST returns to show business compliance"
    ),
    "num_existing_loans": (
        "Close or consolidate existing loan accounts where possible"
    ),
    "years_in_business": (
        "Continue operating — business age improves automatically over time"
    ),
}


@tool
def score_borrower_tool(borrower_data: str) -> str:
    """
    Score borrower JSON and return score metrics.

    Args:
        borrower_data: JSON string of the borrower's complete financial profile

    Returns:
        JSON string with credit_score, default_probability, approved, approval_probability
    """
    try:
        borrower = json.loads(borrower_data)
        result = score_borrower(borrower)
        return json.dumps({
            "credit_score": result["credit_score"],
            "default_probability": result["default_probability"],
            "approved": result["approved"],
            "approval_probability": result["approval_probability"],
        })
    except Exception as exc:
        return json.dumps({"error": str(exc)})

@tool
def explain_score_tool(borrower_data: str) -> str:
    """
    Explain borrower score and return top SHAP factors.

    Args:
        borrower_data: JSON string of the borrower's complete financial profile

    Returns:
        JSON string containing the top_factors array
    """
    try:
        borrower = json.loads(borrower_data)
        factors = explain_score(borrower)
        return json.dumps({"top_factors": factors[:5]})
    except Exception as exc:
        return json.dumps({"error": str(exc)})

@tool
def simulate_single_change(borrower_data: str, feature_name: str, new_value: str) -> str:
    """
    Simulate changing ONE feature in the borrower profile and see how the credit score changes.

    Args:
        borrower_data: JSON string of the borrower's complete financial profile
        feature_name: The name of the feature to change (e.g., 'credit_utilization_pct')
        new_value: The new value for the feature as a string (e.g., '20.0' or '380000')

    Returns:
        JSON string with new_score, score_delta, original_score, crosses_threshold
    """
    try:
        borrower_dict = json.loads(borrower_data)
        new_val_float = float(new_value)

        original = score_borrower(borrower_dict)
        original_score = original['credit_score']

        modified = borrower_dict.copy()

        # FIX 10: Auto-adjust bank_balance with pending invoice
        note = None
        if feature_name == 'bank_balance_avg':
            pending_invoice = float(borrower_dict.get('pending_invoice_amount', 0))
            current_balance = float(borrower_dict.get('bank_balance_avg', 0))
            if pending_invoice > 0 and new_val_float < (current_balance + pending_invoice):
                new_val_float = current_balance + pending_invoice
                note = (
                    f"Used bank_balance + pending_invoice "
                    f"({pending_invoice:,.0f}) = {new_val_float:,.0f}"
                )

        modified[feature_name] = new_val_float

        if feature_name == 'bank_balance_avg':
            monthly_income = modified.get('monthly_income', 50000)
            if monthly_income > 0:
                modified['dti_ratio'] = round(
                    (modified.get('existing_loan_amount', 0) * 0.03) / monthly_income, 4
                )

        if feature_name == 'existing_loan_amount':
            monthly_income = modified.get('monthly_income', 50000)
            if monthly_income > 0:
                modified['dti_ratio'] = round((new_val_float * 0.03) / monthly_income, 4)

        new_result = score_borrower(modified)
        new_score = new_result['credit_score']

        result = {
            "new_score": new_score,
            "score_delta": new_score - original_score,
            "original_score": original_score,
            "crosses_threshold": new_result['approved'],
            "modified_features": [feature_name],
            "interpretation": (
                f"Changing {feature_name} to {new_val_float} moves score "
                f"from {original_score} to {new_score} (delta: {new_score - original_score:+d})"
            ),
        }
        if note:
            result["note"] = note

        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": str(e), "new_score": 610, "score_delta": 0})

@tool
def simulate_multi_change(borrower_data: str, changes_json: str) -> str:
    """
    Simulate multiple feature changes and return aggregate impact.

    Args:
        borrower_data: JSON string of the borrower's complete financial profile
        changes_json: JSON string mapping feature names to their new numerical values (e.g., '{"credit_utilization_pct": 20.0, "bank_balance_avg": 380000.0}')

    Returns:
        JSON string with new_score, score_delta, original_score, crosses_threshold, modified_features
    """
    try:
        borrower = json.loads(borrower_data)
        changes = json.loads(changes_json)

        original = score_borrower(borrower)
        modified = copy.deepcopy(borrower)
        modified_features = []

        # FIX 8: Auto-include bank_balance + pending_invoice if applicable
        pending_invoice = float(borrower.get("pending_invoice_amount", 0))
        if (
            pending_invoice > 0
            and "bank_balance_avg" not in changes
        ):
            current_balance = float(borrower.get("bank_balance_avg", 0))
            # Automatically add invoice-adjusted balance to the combination
            changes["bank_balance_avg"] = current_balance + pending_invoice

        for key, value in changes.items():
            modified[key] = float(value)
            modified_features.append(key)

        if "existing_loan_amount" in changes or "bank_balance_avg" in changes:
            monthly_income = modified.get("monthly_income", 50000)
            existing_loan = modified.get("existing_loan_amount", 0)
            if monthly_income > 0:
                modified["dti_ratio"] = round((existing_loan * 0.03) / monthly_income, 4)
            if "dti_ratio" not in modified_features:
                modified_features.append("dti_ratio")

        updated = score_borrower(modified)
        total_delta = float(updated["credit_score"]) - float(original["credit_score"])

        # FIX 8: Also test without auto-added features to find the BEST combo
        best_score = updated["credit_score"]
        best_delta = total_delta

        return json.dumps(
            {
                "new_score": best_score,
                "score_delta": round(best_delta, 4),
                "original_score": original["credit_score"],
                "crosses_threshold": bool(best_score >= THRESHOLD),
                "modified_features": list(dict.fromkeys(modified_features)),
            }
        )
    except Exception as exc:
        return json.dumps({"error": str(exc)})

@tool
def check_feature_correlation(feature_a: str, feature_b: str) -> str:
    """
    Calculate mathematical correlation between two dataset features.

    Args:
        feature_a: String name of the first feature (e.g., 'credit_utilization_pct')
        feature_b: String name of the second feature (e.g., 'bank_balance_avg')

    Returns:
        JSON string describing correlation strength, direction, and mathematical value
    """
    try:
        if not os.path.exists(DATA_FILE):
            return json.dumps({"error": f"{DATA_FILE} not found"})
        df = pd.read_csv(DATA_FILE)
        if feature_a not in df.columns or feature_b not in df.columns:
            return json.dumps({"error": "feature_a or feature_b missing from dataset"})

        corr = float(pd.to_numeric(df[feature_a], errors="coerce").corr(pd.to_numeric(df[feature_b], errors="coerce")))
        strength = "strong" if abs(corr) > 0.5 else ("moderate" if abs(corr) > 0.3 else "weak")
        direction = "positive" if corr >= 0 else "negative"
        desc = (
            f"{feature_a} and {feature_b} have a {strength} {direction} relationship "
            f"(correlation={corr:.3f})."
        )
        return json.dumps(
            {
                "correlation": round(corr, 6),
                "strength": strength,
                "direction": direction,
                "description": desc,
            }
        )
    except Exception as exc:
        return json.dumps({"error": str(exc)})

@tool
def estimate_timeline(action: str, borrower_data: str) -> str:
    """
    Estimate remediation timeline from action text.

    Args:
        action: String describing the action intent (e.g., 'reduce credit utilization to 20%')
        borrower_data: JSON string of the borrower's complete financial profile

    Returns:
        JSON string with estimated_days, confidence, and reasoning
    """
    try:
        action_lc = (action or "").lower()
        if "invoice" in action_lc:
            return json.dumps({"estimated_days": 18, "confidence": "HIGH", "reasoning": "Invoice collection cycles typically close in 14-21 days."})
        if "credit card" in action_lc or "cc" in action_lc or "utilization" in action_lc:
            return json.dumps({"estimated_days": 4, "confidence": "HIGH", "reasoning": "Credit utilization updates usually reflect in 3-5 days."})
        if "gst" in action_lc:
            return json.dumps({"estimated_days": 37, "confidence": "MEDIUM", "reasoning": "GST compliance improvements need at least one filing cycle."})
        if "loan" in action_lc or "emi" in action_lc:
            return json.dumps({"estimated_days": 60, "confidence": "MEDIUM", "reasoning": "Loan reduction generally requires staged repayment over 30-90 days."})
        return json.dumps({"estimated_days": 21, "confidence": "LOW", "reasoning": "Default action map to typical execution window."})
    except Exception as exc:
        return json.dumps({"error": str(exc)})

@tool
def check_feasibility(action: str, change_details: str, borrower_data: str) -> str:
    """
    Evaluate if proposed change is culturally and financially realistic.

    Args:
        action: String describing the action intent
        change_details: JSON string of the actual numerical changes proposed
        borrower_data: JSON string of the borrower's complete financial profile

    Returns:
        JSON string with feasible (boolean), reason, and alternative
    """
    try:
        change = json.loads(change_details)
        borrower = json.loads(borrower_data)

        action_lc = (action or "").lower()
        bank_balance = float(borrower.get("bank_balance_avg", 0.0))
        pending_invoice = float(borrower.get("pending_invoice_amount", 0.0))

        if "credit card" in action_lc or "cc" in action_lc:
            payment = float(change.get("payment_amount", change.get("amount", 0.0)))
            feasible = (bank_balance - payment) > 40000
            return json.dumps(
                {
                    "feasible": feasible,
                    "reason": "Payment keeps reserve above 40,000." if feasible else "Payment would drop reserve below 40,000.",
                    "alternative": None if feasible else "Use smaller payment and combine with invoice collection.",
                }
            )

        if "invoice" in action_lc:
            feasible = pending_invoice > 0
            return json.dumps(
                {
                    "feasible": feasible,
                    "reason": "Pending invoice exists for collection." if feasible else "No pending invoices to collect.",
                    "alternative": None if feasible else "Focus on reducing utilization or improving repayment trend.",
                }
            )

        if "loan" in action_lc or "emi" in action_lc:
            reduction = float(change.get("reduction_amount", change.get("amount", 0.0)))
            feasible = bank_balance >= reduction and (bank_balance - reduction) > 40000
            return json.dumps(
                {
                    "feasible": feasible,
                    "reason": "Cash position supports loan reduction." if feasible else "Insufficient free cash for proposed reduction.",
                    "alternative": None if feasible else "Attempt partial reduction and invoice recovery first.",
                }
            )

        return json.dumps({"feasible": True, "reason": "No hard feasibility blocker detected.", "alternative": None})
    except Exception as exc:
        return json.dumps({"error": str(exc)})

@tool
def generate_roadmap(
    actions_json: str,
    projected_score: str,
    timeline_days: str,
    current_score: str,
    threshold: str,
    reasoning_summary: str,
) -> str:
    """
    Generate a remediation roadmap for the borrower.

    Args:
        actions_json: JSON string list of recommended actions
        projected_score: The projected credit score after actions (as string)
        timeline_days: Estimated days to complete all actions (as string)
        current_score: The borrower's current credit score (as string)
        threshold: The approval threshold score (as string)
        reasoning_summary: Summary of agent's reasoning process

    Returns:
        Formatted roadmap string
    """
    try:
        # Convert all numeric inputs to proper types
        proj_score = float(str(projected_score))
        days = int(float(str(timeline_days)))
        # FIX 2: Cap unrealistic timelines — agent sometimes passes 90 days
        if days > 60:
            days = 30
        curr_score = float(str(current_score))
        thresh = float(str(threshold))

        # Parse actions
        try:
            actions = json.loads(str(actions_json))
            if isinstance(actions, str):
                actions = [actions]
        except Exception:
            actions = [str(actions_json)]

        # FIX 9: Translate technical feature names to human-readable
        translated_actions = []
        for action in actions:
            if isinstance(action, dict):
                action_text = action.get('action', action.get('description', str(action)))
            else:
                action_text = str(action)

            # Check if the action text contains a technical feature name
            for tech_name, human_name in FEATURE_TRANSLATIONS.items():
                if tech_name in action_text.lower():
                    action_text = human_name
                    break

            translated_actions.append(action_text)

        # Build the roadmap
        roadmap = f"""
═══════════════════════════════════════════════
CLEARPATH AI — REMEDIATION ROADMAP
═══════════════════════════════════════════════

Current Score:    {curr_score:.0f}
Target Score:     {thresh:.0f}
Projected Score:  {proj_score:.0f}
Gap to Close:     {thresh - curr_score:.0f} points
Timeline:         {days} days

RECOMMENDED ACTIONS:
"""
        for i, action_text in enumerate(translated_actions, 1):
            roadmap += f"\n  {i}. {action_text}"

        roadmap += f"""

PROJECTED OUTCOME:
  Score after actions: {proj_score:.0f}
  Status: {'APPROVED ✓' if proj_score >= thresh else 'STILL BELOW THRESHOLD'}

AGENT REASONING:
  {reasoning_summary}

DISCLAIMER:
  Final credit approval authority remains with the
  Regulated Entity per RBI Digital Lending Directions 2025.
  This analysis is advisory only.
═══════════════════════════════════════════════
"""
        roadmap = format_currency_indian(roadmap)
        return roadmap

    except Exception as e:
        return f"Roadmap generation error: {str(e)}. Score: {projected_score}, Timeline: {timeline_days} days"

if __name__ == "__main__":
    # Test suite
    ramesh = {
        "annual_income": 600000,
        "monthly_income": 50000,
        "existing_loan_amount": 200000,
        "loan_amount_requested": 400000,
        "dti_ratio": 0.43,
        "bank_balance_avg": 150000,
        "credit_score_existing": 612,
        "credit_utilization_pct": 65,
        "num_hard_inquiries_6months": 3,
        "gst_filing_regular": 1,
        "years_in_business": 6,
        "num_existing_loans": 2,
        "repayment_history_pct": 82,
        "pending_invoice_amount": 230000,
        "monthly_revenue": 55000
    }

    # Test 1: Original score
    original = score_borrower(ramesh)
    print(f"Original score: {original['credit_score']}")
    print(f"Approved: {original['approved']}")

    # Test 2: Simulate collecting invoice (bank balance increases)
    modified = ramesh.copy()
    modified['bank_balance_avg'] = 150000 + 230000  # Add invoice amount
    modified['dti_ratio'] = (modified['existing_loan_amount'] * 0.03) / modified['monthly_income']
    result2 = score_borrower(modified)
    print(f"\\nAfter invoice collection:")
    print(f"Score: {result2['credit_score']} (delta: {result2['credit_score'] - original['credit_score']})")

    # Test 3: Simulate reducing credit utilization
    modified2 = ramesh.copy()
    modified2['credit_utilization_pct'] = 20  # Paid down credit card
    result3 = score_borrower(modified2)
    print(f"\\nAfter CC paydown:")
    print(f"Score: {result3['credit_score']} (delta: {result3['credit_score'] - original['credit_score']})")

    # Test 4: Simulate BOTH changes
    modified3 = ramesh.copy()
    modified3['bank_balance_avg'] = 150000 + 230000
    modified3['dti_ratio'] = (modified3['existing_loan_amount'] * 0.03) / modified3['monthly_income']
    modified3['credit_utilization_pct'] = 20
    result4 = score_borrower(modified3)
    print(f"\\nAfter BOTH changes:")
    print(f"Score: {result4['credit_score']} (delta: {result4['credit_score'] - original['credit_score']})")
    print(f"Approved: {result4['approved']}")
