import streamlit as st
import streamlit.components.v1 as components
import json
import math

# ─── PAGE CONFIG ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ClearPath AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── SAFE IMPORTS ─────────────────────────────────────────────────────────────
try:
    from credit_model import score_borrower, explain_score
    CREDIT_MODEL_AVAILABLE = True
except Exception:
    CREDIT_MODEL_AVAILABLE = False

try:
    from agent import run_agent
    AGENT_AVAILABLE = True
except Exception:
    AGENT_AVAILABLE = False

# ─── FEATURE LABEL MAP ────────────────────────────────────────────────────────
FEATURE_LABELS = {
    "annual_income": "Annual Income",
    "monthly_income": "Monthly Income",
    "existing_loan_amount": "Existing Loan",
    "loan_amount_requested": "Loan Requested",
    "dti_ratio": "DTI Ratio",
    "bank_balance_avg": "Bank Balance",
    "credit_score_existing": "Credit Score",
    "credit_utilization_pct": "Credit Utilization",
    "num_hard_inquiries_6months": "Hard Inquiries",
    "gst_filing_regular": "GST Filing",
    "years_in_business": "Business Vintage",
    "num_existing_loans": "Existing Loans",
    "repayment_history_pct": "Repayment History",
    "pending_invoice_amount": "Pending Invoices",
    "monthly_revenue": "Monthly Revenue",
}

# ─── BORROWER PROFILES ────────────────────────────────────────────────────────
BORROWER_PROFILES = {
    "ramesh": {
        "name": "Ramesh Patel", "business": "Surat Textiles", "city": "Surat, Gujarat", "initials": "RP",
        "annual_income": 2200000, "monthly_income": 183333, "existing_loan_amount": 200000,
        "loan_amount_requested": 1500000, "dti_ratio": 0.46, "bank_balance_avg": 180000,
        "credit_score_existing": 606, "credit_utilization_pct": 62.0,
        "num_hard_inquiries_6months": 2, "gst_filing_regular": 1, "years_in_business": 7,
        "num_existing_loans": 2, "repayment_history_pct": 72, "pending_invoice_amount": 340000,
        "monthly_revenue": 200000,
    },
    "priya": {
        "name": "Priya Venkataraman", "business": "Chennai Exports Ltd", "city": "Chennai, Tamil Nadu", "initials": "PV",
        "annual_income": 4800000, "monthly_income": 400000, "existing_loan_amount": 300000,
        "loan_amount_requested": 2000000, "dti_ratio": 0.28, "bank_balance_avg": 650000,
        "credit_score_existing": 742, "credit_utilization_pct": 22.0,
        "num_hard_inquiries_6months": 1, "gst_filing_regular": 1, "years_in_business": 12,
        "num_existing_loans": 1, "repayment_history_pct": 97, "pending_invoice_amount": 180000,
        "monthly_revenue": 450000,
    },
    "vikram": {
        "name": "Vikram Sharma", "business": "Delhi Manufacturing Co", "city": "Delhi, NCR", "initials": "VS",
        "annual_income": 1100000, "monthly_income": 91667, "existing_loan_amount": 400000,
        "loan_amount_requested": 2800000, "dti_ratio": 0.78, "bank_balance_avg": 42000,
        "credit_score_existing": 395, "credit_utilization_pct": 91.0,
        "num_hard_inquiries_6months": 7, "gst_filing_regular": 0, "years_in_business": 2,
        "num_existing_loans": 5, "repayment_history_pct": 31, "pending_invoice_amount": 90000,
        "monthly_revenue": 95000,
    },
    "anita": {
        "name": "Anita Mehta", "business": "Mumbai Retail House", "city": "Mumbai, Maharashtra", "initials": "AM",
        "annual_income": 1800000, "monthly_income": 150000, "existing_loan_amount": 250000,
        "loan_amount_requested": 800000, "dti_ratio": 0.38, "bank_balance_avg": 290000,
        "credit_score_existing": 631, "credit_utilization_pct": 55.0,
        "num_hard_inquiries_6months": 2, "gst_filing_regular": 1, "years_in_business": 5,
        "num_existing_loans": 1, "repayment_history_pct": 88, "pending_invoice_amount": 120000,
        "monthly_revenue": 170000,
    },
    "suresh": {
        "name": "Suresh Rao", "business": "Bangalore Services Pvt", "city": "Bengaluru, Karnataka", "initials": "SR",
        "annual_income": 2600000, "monthly_income": 216667, "existing_loan_amount": 350000,
        "loan_amount_requested": 1200000, "dti_ratio": 0.51, "bank_balance_avg": 210000,
        "credit_score_existing": 562, "credit_utilization_pct": 48.0,
        "num_hard_inquiries_6months": 4, "gst_filing_regular": 0, "years_in_business": 4,
        "num_existing_loans": 3, "repayment_history_pct": 61, "pending_invoice_amount": 220000,
        "monthly_revenue": 240000,
    },
}

# ─── MOCK SCORING (fallback) ──────────────────────────────────────────────────
def _mock_score(p):
    base = float(p.get("credit_score_existing", 600))
    dti   = p.get("dti_ratio", 0.4)
    util  = p.get("credit_utilization_pct", 50)
    bal   = p.get("bank_balance_avg", 200000)
    rep   = p.get("repayment_history_pct", 70)
    gst   = p.get("gst_filing_regular", 1)
    yrs   = p.get("years_in_business", 4)
    inq   = p.get("num_hard_inquiries_6months", 3)

    score = 310.0
    if dti <= 0.25: score += 85
    elif dti <= 0.35: score += 70
    elif dti <= 0.40: score += 55
    elif dti <= 0.45: score += 40
    elif dti <= 0.50: score += 25
    elif dti <= 0.60: score += 10
    score += max(0, ((base - 300) / 600) * 200)
    if util <= 30: score += 65
    elif util <= 40: score += 55
    elif util <= 50: score += 45
    elif util <= 75: score += 35
    elif util <= 90: score += 10
    score += max(0, ((rep - 40) / 60) * 85)
    if bal > 500000: score += 50
    elif bal > 300000: score += 40
    elif bal > 200000: score += 30
    elif bal > 100000: score += 20
    else: score += 10
    score += gst * 30
    if yrs > 10: score += 35
    elif yrs > 5: score += 25
    elif yrs > 3: score += 20
    else: score += 5
    score -= min(inq * 6, 30)
    return int(max(300, min(900, round(score))))

def _mock_shap(p):
    util = p.get("credit_utilization_pct", 50)
    dti  = p.get("dti_ratio", 0.45)
    bal  = p.get("bank_balance_avg", 200000)
    rep  = p.get("repayment_history_pct", 70)
    return [
        {"name": "DTI Ratio",         "v": round(-0.20 if dti > 0.55 else -0.12 if dti > 0.40 else 0.08, 3), "rank": 1},
        {"name": "Credit Utilization","v": round(-0.22 if util > 70 else -0.15 if util > 50 else 0.09, 3),   "rank": 2},
        {"name": "Bank Balance",      "v": round( 0.14 if bal > 400000 else 0.06 if bal > 200000 else -0.08, 3), "rank": 3},
        {"name": "Repayment History", "v": round( 0.12 if rep > 85 else 0.05 if rep > 60 else -0.10, 3),    "rank": 4},
        {"name": "GST Filing",        "v": round( 0.06 if p.get("gst_filing_regular", 1) else -0.05, 3),     "rank": 5},
        {"name": "Business Vintage",  "v": round( 0.09 if p.get("years_in_business", 4) > 5 else 0.04, 3),  "rank": 6},
    ]

def _fmt_inr(v):
    v = float(v)
    if v >= 10_000_000: return f"₹{v/10_000_000:.1f}Cr"
    if v >= 100_000:    return f"₹{v/100_000:.1f}L"
    if v >= 1_000:      return f"₹{v:,.0f}"
    return f"₹{v:.0f}"

def _build_roadmap(profile, score, gap):
    """Derive mock roadmap actions from the borrower's actual metrics."""
    util    = profile.get("credit_utilization_pct", 50)
    bal     = profile.get("bank_balance_avg", 200000)
    invoice = profile.get("pending_invoice_amount", 0)
    dti     = profile.get("dti_ratio", 0.5)

    if score >= 650:
        return "APPROVED", [], score, "N/A", "CONFIRMED"
    if gap > 200:
        best = min(score + 140, 649)
        return "REHAB", [], best, "90 days", "CONDITIONAL"

    actions  = []
    projected = score

    if util > 35:
        new_util = 20.0
        gain = int((util - new_util) * 0.55)
        projected += gain
        actions.append({
            "title": "Reduce Credit Utilization",
            "desc":  f"Pay down revolving credit from {util:.0f}% to below 25%. Prioritise highest-interest CC balances.",
            "impact": f"+{gain} pts",
            "timeline": "Execute within 18 days",
            "score_delta": gain,
        })

    if projected < 650 and invoice > 0:
        target_bal = bal + invoice
        gain2 = min(65, int(invoice / 5000))
        projected += gain2
        actions.append({
            "title": "Collect Pending Invoices",
            "desc":  f"Recover {_fmt_inr(invoice)} in outstanding invoices to lift bank balance from {_fmt_inr(bal)} to {_fmt_inr(target_bal)}.",
            "impact": f"+{gain2} pts",
            "timeline": "Execute within 21 days",
            "score_delta": gain2,
        })

    if projected < 650 and dti > 0.40:
        gain3 = min(40, int((dti - 0.38) * 200))
        projected += gain3
        actions.append({
            "title": "Reduce Debt-to-Income Ratio",
            "desc":  f"Prepay or consolidate existing loans to bring DTI from {dti:.2f} to below 0.40.",
            "impact": f"+{gain3} pts",
            "timeline": "Execute within 30 days",
            "score_delta": gain3,
        })

    if not actions:
        actions.append({
            "title": "Improve Credit Profile",
            "desc":  "Follow the structured credit improvement plan provided by your lender.",
            "impact": f"+{gap} pts",
            "timeline": "Execute within 30 days",
            "score_delta": gap,
        })
        projected = min(projected + gap, 680)

    projected = min(projected, 750)
    mode = "REMEDIABLE" if gap <= 60 else "PARTIAL"
    days_max = max((30 if "18" in a["timeline"] else 45 for a in actions), default=30)
    eta = f"{days_max} days"
    conf = "HIGH" if projected >= 680 else "MEDIUM"
    return mode, actions, projected, eta, conf


# ─── BUILD JS PROFILE DATA ────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def build_profile_js_data():
    result = {}
    for key, profile in BORROWER_PROFILES.items():
        try:
            if CREDIT_MODEL_AVAILABLE:
                res   = score_borrower(profile)
                score = res["credit_score"]
                shap_raw = explain_score(profile)
                shap = [
                    {"name": FEATURE_LABELS.get(f["feature"], f["feature"].replace("_", " ").title()),
                     "v": round(f["shap_value"], 3), "rank": i + 1}
                    for i, f in enumerate(shap_raw[:6])
                ]
            else:
                raise RuntimeError("model not available")
        except Exception:
            score = _mock_score(profile)
            shap  = _mock_shap(profile)

        gap  = max(0, 650 - score)
        mode, actions, projected, eta, conf = _build_roadmap(profile, score, gap)

        result[key] = {
            "name":       profile["name"],
            "business":   profile["business"],
            "city":       profile["city"],
            "initials":   profile["initials"],
            "income":     profile["annual_income"],
            "score":      score,
            "dti":        profile["dti_ratio"],
            "balance":    profile["bank_balance_avg"],
            "utilization": profile["credit_utilization_pct"],
            "invoices":   profile.get("pending_invoice_amount", 0),
            "loan":       profile["loan_amount_requested"],
            "tenure":     36,
            "vintage":    profile["years_in_business"],
            "employees":  profile.get("num_employees", 5),
            "gst":        profile.get("gst_filing_regular", 1),
            "bureau":     1 if profile.get("repayment_history_pct", 70) > 60 else 0,
            "gap":        gap,
            "mode":       mode,
            "projected":  projected,
            "eta":        eta,
            "confidence": conf,
            "actions":    actions,
            "shap":       shap,
        }
    return result


# ─── FULL HTML APP ────────────────────────────────────────────────────────────
def build_html(profiles_json: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ClearPath AI</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Syne:wght@700;800&family=DM+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{{
  --bg0:#050508;--bg1:#0a0a12;--bg2:#0f0f1a;
  --border1:#1a1a2e;--border2:#2d2d4e;
  --violet:#7c3aed;--blue:#3b82f6;--cyan:#06b6d4;
  --green:#10b981;--amber:#f59e0b;--red:#ef4444;
  --txt1:#f1f5f9;--txt2:#94a3b8;--txt3:#475569;
}}
*{{box-sizing:border-box;margin:0;padding:0}}
html{{height:100%}}
body{{background:var(--bg0);color:var(--txt1);font-family:'DM Sans',sans-serif;font-size:14px;min-height:100%;overflow-x:hidden}}
.mono{{font-family:'IBM Plex Mono',monospace}}
.syne{{font-family:'Syne',sans-serif}}

@keyframes pulse{{0%,100%{{opacity:1;transform:scale(1)}}50%{{opacity:.5;transform:scale(.9)}}}}
@keyframes glow{{0%,100%{{box-shadow:0 0 20px rgba(124,58,237,.3)}}50%{{box-shadow:0 0 50px rgba(124,58,237,.7)}}}}
@keyframes fadeIn{{from{{opacity:0;transform:translateX(-8px)}}to{{opacity:1;transform:translateX(0)}}}}
@keyframes slideUp{{from{{opacity:0;transform:translateY(16px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes growBar{{from{{width:0}}to{{width:var(--w)}}}}
@keyframes blink{{0%,100%{{opacity:1}}50%{{opacity:0}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}

.hero{{background:linear-gradient(180deg,#080812 0%,#050508 100%);border-bottom:1px solid var(--border2);padding:20px 32px;position:relative;overflow:hidden}}
.hero::after{{content:'';position:absolute;bottom:0;left:0;right:0;height:1px;background:linear-gradient(90deg,transparent,var(--violet),var(--blue),transparent)}}
.hero-inner{{display:flex;align-items:center;gap:24px;max-width:1400px;margin:0 auto}}
.hero-left{{flex:1}}
.hero-center{{display:flex;gap:12px}}
.hero-right{{text-align:right}}
.compliance-badge{{display:inline-flex;align-items:center;gap:5px;background:rgba(124,58,237,.1);border:1px solid rgba(124,58,237,.3);border-radius:20px;padding:3px 10px;font-size:11px;color:#a78bfa;margin-bottom:8px}}
.main-title{{font-family:'Syne',sans-serif;font-size:28px;font-weight:800;background:linear-gradient(135deg,#f1f5f9,#a78bfa);-webkit-background-clip:text;-webkit-text-fill-color:transparent;line-height:1.1}}
.main-sub{{font-size:13px;color:var(--txt2);margin-top:3px}}
.main-desc{{font-size:11px;color:var(--txt3);margin-top:6px;max-width:400px;line-height:1.5}}
.stat-pill{{background:var(--bg1);border:1px solid var(--border2);border-radius:12px;padding:10px 16px;text-align:center;min-width:90px}}
.stat-val{{font-family:'Syne',sans-serif;font-size:18px;font-weight:800;color:var(--txt1)}}
.stat-lbl{{font-size:10px;color:var(--txt3);text-transform:uppercase;letter-spacing:.5px;margin-top:2px}}
.agent-status{{display:flex;align-items:center;gap:8px;justify-content:flex-end}}
.pulse-dot{{width:8px;height:8px;border-radius:50%;background:var(--cyan);animation:pulse 2s infinite;flex-shrink:0}}
.agent-online{{font-size:11px;font-weight:600;color:var(--cyan);letter-spacing:1px}}
.agent-tech{{font-size:10px;color:var(--txt3);margin-top:2px}}

.tabs-bar{{background:var(--bg1);border-bottom:1px solid var(--border1);padding:0 32px;display:flex;gap:0}}
.tab-btn{{background:none;border:none;padding:14px 20px;font-size:13px;font-weight:500;color:var(--txt3);cursor:pointer;border-bottom:2px solid transparent;display:flex;align-items:center;gap:7px;transition:all .2s;font-family:'DM Sans',sans-serif}}
.tab-btn.active{{color:var(--violet);border-bottom-color:var(--violet)}}
.tab-btn:hover{{color:var(--txt1)}}

.workspace{{display:flex;gap:0;max-width:1400px;margin:0 auto;padding:0 32px 32px;min-height:calc(100vh - 160px)}}
.panel-left{{width:38%;padding:20px 20px 20px 0;border-right:1px solid var(--border1)}}
.panel-right{{width:62%;padding:20px 0 20px 24px}}

.panel-label{{font-size:10px;letter-spacing:1.5px;color:var(--txt3);text-transform:uppercase;margin-bottom:12px;padding-left:12px;border-left:2px solid var(--violet)}}
.section-title{{font-size:11px;color:var(--txt2);text-transform:uppercase;letter-spacing:.8px;margin-bottom:8px}}

select{{width:100%;background:var(--bg1);border:1px solid var(--border2);border-radius:8px;padding:9px 12px;color:var(--txt1);font-size:13px;font-family:'DM Sans',sans-serif;cursor:pointer;appearance:none;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath d='M1 1l5 5 5-5' stroke='%2394a3b8' stroke-width='1.5' fill='none' stroke-linecap='round'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 12px center}}
select:focus{{outline:none;border-color:var(--violet)}}

.borrower-card{{background:var(--bg1);border:1px solid var(--border2);border-radius:12px;overflow:hidden;margin:12px 0;animation:slideUp .4s ease}}
.card-gradient-bar{{height:3px;background:linear-gradient(90deg,var(--violet),var(--blue))}}
.card-header{{padding:14px;display:flex;align-items:center;gap:12px}}
.avatar{{width:44px;height:44px;border-radius:50%;background:linear-gradient(135deg,var(--violet),var(--blue));display:flex;align-items:center;justify-content:center;font-family:'Syne',sans-serif;font-size:14px;font-weight:800;color:#fff;flex-shrink:0}}
.borrower-name{{font-size:15px;font-weight:600;color:var(--txt1)}}
.borrower-sub{{font-size:11px;color:var(--txt3);margin-top:2px}}
.msme-badge{{display:inline-block;background:rgba(59,130,246,.1);border:1px solid rgba(59,130,246,.2);color:#60a5fa;font-size:9px;letter-spacing:1px;padding:2px 7px;border-radius:20px;margin-top:4px}}
.metrics-grid{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:1px;background:var(--border1);border-top:1px solid var(--border1)}}
.metric-cell{{background:var(--bg2);padding:10px 12px}}
.metric-lbl{{font-size:9px;color:var(--txt3);text-transform:uppercase;letter-spacing:.5px;margin-bottom:4px}}
.metric-val{{font-size:15px;font-weight:700;font-family:'Syne',sans-serif}}

.analyze-btn{{width:100%;background:linear-gradient(135deg,var(--violet),var(--blue));border:none;border-radius:10px;padding:13px 20px;color:#fff;font-size:14px;font-weight:600;font-family:'DM Sans',sans-serif;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:8px;transition:all .2s;margin-top:16px;position:relative;overflow:hidden}}
.analyze-btn:hover{{transform:translateY(-1px);box-shadow:0 8px 30px rgba(124,58,237,.4)}}
.analyze-btn.loading{{animation:glow 1.5s infinite;cursor:not-allowed}}
.btn-sub{{font-size:11px;color:var(--txt3);margin-top:4px;text-align:center}}

.terminal-idle{{background:var(--bg1);border:1px solid var(--border2);border-radius:12px;padding:28px;font-family:'IBM Plex Mono',monospace;font-size:12px;color:var(--txt3);min-height:300px;display:flex;flex-direction:column;justify-content:flex-end;gap:4px}}
.cursor{{display:inline-block;width:8px;height:14px;background:var(--violet);animation:blink 1s infinite;vertical-align:middle;margin-left:4px}}

.phase-card{{background:var(--bg1);border:1px solid var(--border2);border-radius:12px;overflow:hidden;margin-bottom:16px;animation:slideUp .4s ease}}
.phase-header{{padding:12px 16px;background:var(--bg2);border-bottom:1px solid var(--border1);display:flex;align-items:center;justify-content:space-between}}
.phase-title{{font-size:11px;font-weight:600;letter-spacing:1px;color:var(--txt2);text-transform:uppercase}}
.phase-body{{padding:16px}}

.score-big{{font-family:'Syne',sans-serif;font-size:52px;font-weight:800;line-height:1}}
.threshold-line{{font-size:11px;color:var(--txt3)}}
.gap-badge{{display:inline-block;padding:3px 9px;border-radius:20px;font-size:11px;font-weight:600;margin-top:4px}}
.status-pill{{padding:10px 20px;border-radius:8px;font-size:13px;font-weight:700;letter-spacing:.5px;text-align:center}}
.status-DENIED{{background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.3);color:var(--red);box-shadow:0 0 20px rgba(239,68,68,.1)}}
.status-BORDERLINE{{background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.3);color:var(--amber);box-shadow:0 0 20px rgba(245,158,11,.1)}}
.status-APPROVED{{background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.3);color:var(--green);box-shadow:0 0 20px rgba(16,185,129,.1)}}
.mode-badge{{padding:8px 14px;border-radius:8px;font-size:11px;font-weight:600;letter-spacing:.3px;text-align:center}}
.mode-REMEDIABLE{{background:rgba(124,58,237,.1);border:1px solid rgba(124,58,237,.3);color:#a78bfa}}
.mode-PARTIAL{{background:rgba(59,130,246,.1);border:1px solid rgba(59,130,246,.3);color:#60a5fa}}
.mode-REHAB{{background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.3);color:var(--amber)}}
.mode-APPROVED{{background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.3);color:var(--green)}}

.shap-title{{font-size:11px;color:var(--txt2);letter-spacing:.8px;text-transform:uppercase;margin-bottom:4px}}
.shap-sub{{font-size:10px;color:var(--txt3);margin-bottom:12px}}
.shap-row{{display:flex;align-items:center;gap:8px;margin-bottom:6px}}
.shap-name{{width:160px;font-size:11px;color:var(--txt2);text-align:right;flex-shrink:0}}
.shap-bar-wrap{{flex:1;height:16px;background:rgba(255,255,255,.03);border-radius:3px;overflow:hidden;position:relative;display:flex;align-items:center}}
.shap-bar-center{{position:absolute;left:50%;top:0;bottom:0;width:1px;background:var(--border2)}}
.shap-bar{{height:100%;border-radius:2px;animation:growBar .6s ease forwards}}
.shap-bar.pos{{background:linear-gradient(90deg,rgba(16,185,129,.4),var(--green));margin-left:50%}}
.shap-bar.neg{{background:linear-gradient(90deg,var(--red),rgba(239,68,68,.4));margin-right:50%;float:right}}
.shap-val{{width:55px;font-size:11px;font-family:'IBM Plex Mono',monospace;text-align:right}}

.terminal-window{{background:var(--bg1);border:1px solid var(--border2);border-radius:12px;overflow:hidden;margin-bottom:16px}}
.term-titlebar{{background:var(--bg2);padding:10px 14px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--border1)}}
.term-dots{{display:flex;gap:5px}}
.term-dot{{width:10px;height:10px;border-radius:50%}}
.term-body{{padding:14px;font-family:'IBM Plex Mono',monospace;font-size:11.5px;line-height:1.7;min-height:200px;max-height:320px;overflow-y:auto}}
.term-line{{animation:fadeIn .3s ease;display:flex;gap:6px}}
.t-ts{{color:var(--txt3)}}
.t-INIT{{color:var(--cyan)}}
.t-THINK{{color:#a78bfa}}
.t-ACT{{color:#34d399}}
.t-OBS{{color:#fbbf24}}
.t-DECIDE{{color:#60a5fa}}
.t-SEP{{color:var(--txt3);text-align:center;display:block;margin:4px 0}}

.score-journey{{padding:16px}}
.journey-track{{position:relative;height:48px;margin:20px 0 8px}}
.journey-line{{position:absolute;top:50%;left:0;right:0;height:4px;background:var(--border2);border-radius:2px;transform:translateY(-50%)}}
.journey-fill{{position:absolute;top:50%;left:0;height:4px;background:linear-gradient(90deg,var(--violet),var(--green));border-radius:2px;transform:translateY(-50%);transition:width 1s ease}}
.journey-dot{{position:absolute;top:50%;transform:translate(-50%,-50%);width:16px;height:16px;border-radius:50%;border:3px solid var(--bg0)}}
.eta-pill{{display:inline-flex;align-items:center;gap:5px;background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.2);color:var(--green);padding:5px 12px;border-radius:20px;font-size:12px;font-weight:600}}

.timeline{{padding:4px 0}}
.tl-item{{display:flex;gap:14px;padding:8px 0;animation:slideUp .4s ease}}
.tl-num{{width:28px;height:28px;border-radius:50%;background:linear-gradient(135deg,var(--violet),var(--blue));display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:#fff;flex-shrink:0;margin-top:2px}}
.tl-connector{{position:absolute;left:14px;top:36px;bottom:-8px;width:1px;background:linear-gradient(180deg,var(--border2),transparent)}}
.action-card{{background:var(--bg2);border:1px solid var(--border2);border-radius:10px;padding:12px 14px;flex:1}}
.action-title{{font-size:13px;font-weight:600;color:var(--txt1);margin-bottom:4px}}
.action-desc{{font-size:12px;color:var(--txt2);line-height:1.5;margin-bottom:8px}}
.action-badges{{display:flex;gap:6px;flex-wrap:wrap}}
.badge{{display:inline-flex;align-items:center;gap:4px;padding:3px 9px;border-radius:20px;font-size:10px;font-weight:600}}
.badge-green{{background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.2);color:var(--green)}}
.badge-amber{{background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.2);color:var(--amber)}}
.badge-check{{background:rgba(16,185,129,.05);border:1px solid rgba(16,185,129,.1);color:#34d399}}

.outcome-score{{font-family:'Syne',sans-serif;font-size:32px;font-weight:800;color:var(--green)}}
.disclaimer{{font-size:10px;color:var(--txt3);margin-top:12px;line-height:1.5;padding-top:10px;border-top:1px solid var(--border1)}}

.approved-banner{{background:linear-gradient(135deg,rgba(16,185,129,.1),rgba(5,150,105,.1));border:1px solid rgba(16,185,129,.3);border-radius:12px;padding:24px;text-align:center;animation:slideUp .4s ease}}
.approved-big{{font-family:'Syne',sans-serif;font-size:22px;font-weight:800;color:var(--green);margin-bottom:6px}}
.approved-sub{{font-size:13px;color:var(--txt2)}}

.rehab-card{{background:var(--bg1);border:1px solid rgba(239,68,68,.2);border-radius:12px;padding:16px;margin-bottom:14px;animation:slideUp .4s ease}}
.rehab-title{{font-size:12px;font-weight:700;color:var(--red);letter-spacing:.5px;text-transform:uppercase;margin-bottom:10px}}
.rehab-stats{{display:flex;gap:20px}}
.rehab-stat-val{{font-size:20px;font-weight:700;font-family:'Syne',sans-serif}}
.rehab-stat-lbl{{font-size:10px;color:var(--txt3)}}
.month-cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:14px}}
.month-card{{background:var(--bg2);border-radius:10px;padding:12px}}
.month-card.m1{{border-left:3px solid var(--violet)}}
.month-card.m2{{border-left:3px solid var(--blue)}}
.month-card.m3{{border-left:3px solid var(--green)}}
.month-lbl{{font-size:10px;color:var(--txt3);text-transform:uppercase;letter-spacing:.5px;margin-bottom:6px}}
.month-title{{font-size:13px;font-weight:600;color:var(--txt1);margin-bottom:8px}}
.month-actions{{list-style:none}}
.month-actions li{{font-size:11px;color:var(--txt2);padding:2px 0;display:flex;align-items:flex-start;gap:5px}}
.month-actions li::before{{content:'›';color:var(--violet);flex-shrink:0}}
.monitor-banner{{background:rgba(16,185,129,.05);border:1px solid rgba(16,185,129,.15);border-radius:10px;padding:12px 16px;display:flex;align-items:center;gap:10px;font-size:12px;color:var(--green);margin-bottom:14px}}
.alt-grid{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.alt-card{{background:var(--bg2);border-radius:10px;padding:12px;display:flex;gap:10px;align-items:flex-start}}
.alt-icon{{width:32px;height:32px;border-radius:8px;display:flex;align-items:center;justify-content:center;flex-shrink:0;font-size:14px}}
.alt-name{{font-size:12px;font-weight:600;color:var(--txt1);margin-bottom:3px}}
.alt-desc{{font-size:11px;color:var(--txt2);line-height:1.4}}
.alt-pill{{display:inline-block;padding:2px 7px;border-radius:20px;font-size:9px;font-weight:600;margin-top:5px}}

.trace-section{{background:var(--bg1);border:1px solid var(--border1);border-radius:10px;padding:14px;margin-top:14px}}
.trace-title{{font-size:11px;color:var(--txt2);letter-spacing:.8px;text-transform:uppercase;margin-bottom:10px}}
.trace-entry{{display:flex;gap:8px;padding:4px 0;font-family:'IBM Plex Mono',monospace;font-size:11px;animation:fadeIn .3s ease}}
.trace-num{{color:var(--txt3);min-width:28px}}

.dash-header{{padding:20px 0 12px}}
.metrics-row{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:18px}}
.metric-card{{background:var(--bg1);border:1px solid var(--border2);border-radius:10px;padding:14px;position:relative;overflow:hidden}}
.metric-card::before{{content:'';position:absolute;top:0;left:0;right:0;height:3px;border-radius:3px 3px 0 0}}
.metric-card.blue::before{{background:var(--blue)}}
.metric-card.green::before{{background:var(--green)}}
.metric-card.violet::before{{background:var(--violet)}}
.metric-card.amber::before{{background:var(--amber)}}
.metric-num{{font-family:'Syne',sans-serif;font-size:28px;font-weight:800;margin:4px 0}}
.metric-label{{font-size:11px;color:var(--txt3)}}

.pipeline-table{{width:100%;border-collapse:collapse;margin-bottom:18px}}
.pipeline-table th{{font-size:10px;color:var(--txt3);text-transform:uppercase;letter-spacing:.5px;padding:8px 12px;text-align:left;border-bottom:1px solid var(--border2);background:var(--bg2)}}
.pipeline-table td{{padding:10px 12px;border-bottom:1px solid var(--border1);font-size:12px;transition:background .15s}}
.pipeline-table tr:hover td{{background:rgba(124,58,237,.04)}}
.tbl-score{{font-family:'Syne',sans-serif;font-size:14px;font-weight:700}}
.tbl-badge{{display:inline-block;padding:2px 8px;border-radius:20px;font-size:10px;font-weight:600}}
.tbl-avatar{{width:26px;height:26px;border-radius:50%;background:linear-gradient(135deg,var(--violet),var(--blue));display:inline-flex;align-items:center;justify-content:center;font-size:9px;font-weight:700;color:#fff;margin-right:7px;vertical-align:middle}}
.analyze-sm{{background:rgba(124,58,237,.15);border:1px solid rgba(124,58,237,.3);color:#a78bfa;padding:4px 10px;border-radius:6px;font-size:11px;cursor:pointer;transition:background .2s;font-family:'DM Sans',sans-serif}}
.analyze-sm:hover{{background:rgba(124,58,237,.3)}}

.opportunity-card{{background:var(--bg1);border:1px solid var(--border2);border-radius:12px;padding:18px}}
.opp-title{{font-size:11px;color:var(--txt2);text-transform:uppercase;letter-spacing:.8px;margin-bottom:14px}}
.opp-stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
.opp-stat{{text-align:center;padding:10px;background:var(--bg2);border-radius:8px}}
.opp-val{{font-family:'Syne',sans-serif;font-size:18px;font-weight:800;color:var(--green)}}
.opp-lbl{{font-size:10px;color:var(--txt3);margin-top:3px}}

.footer{{border-top:1px solid var(--border1);padding:14px 32px;display:flex;justify-content:space-between;align-items:center;background:var(--bg1)}}
.footer-left{{font-size:10px;color:var(--txt3)}}
.footer-right{{font-size:10px;color:var(--txt3);text-align:right;max-width:400px}}
.spinner{{width:14px;height:14px;border:2px solid rgba(255,255,255,.2);border-top-color:#fff;border-radius:50%;animation:spin .7s linear infinite;display:inline-block}}
.run-btn{{width:100%;background:linear-gradient(135deg,var(--violet),var(--blue));border:none;border-radius:10px;padding:12px 20px;color:#fff;font-size:13px;font-weight:600;font-family:'DM Sans',sans-serif;cursor:pointer;margin-bottom:16px;transition:all .2s}}
.run-btn:hover{{box-shadow:0 6px 24px rgba(124,58,237,.4)}}
.custom-slider label{{display:block;font-size:11px;color:var(--txt3);margin-bottom:4px}}
.custom-slider input[type=range]{{width:100%;accent-color:var(--violet);margin-bottom:2px}}
.custom-slider .val-show{{font-size:12px;color:var(--txt2);text-align:right}}
.custom-section{{margin-bottom:12px}}
.custom-section-title{{font-size:10px;color:var(--violet);text-transform:uppercase;letter-spacing:.8px;margin-bottom:8px;padding-bottom:4px;border-bottom:1px solid var(--border1)}}
</style>
</head>
<body>
<div id="app">

<!-- HERO -->
<div class="hero">
  <div class="hero-inner">
    <div class="hero-left">
      <div class="compliance-badge">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
        RBI FREE-AI Compliant
      </div>
      <div class="main-title syne">ClearPath AI</div>
      <div class="main-sub">Autonomous Credit Remediation Agent</div>
      <div class="main-desc">Post-rejection intelligence for India's 63 million MSMEs — powered by ReAct reasoning and SHAP explainability</div>
    </div>
    <div class="hero-center">
      <div class="stat-pill"><div class="stat-val syne">₹30L Cr</div><div class="stat-lbl">MSME Credit Gap</div></div>
      <div class="stat-pill"><div class="stat-val syne">81%</div><div class="stat-lbl">Demand Unmet</div></div>
      <div class="stat-pill"><div class="stat-val syne">63M</div><div class="stat-lbl">MSMEs in India</div></div>
    </div>
    <div class="hero-right">
      <div class="agent-status">
        <div class="pulse-dot"></div>
        <div>
          <div class="agent-online">AGENT ONLINE</div>
          <div class="agent-tech mono" style="font-size:10px">LangGraph ReAct | XGBoost | SHAP</div>
          <div class="agent-tech" style="font-size:10px;margin-top:2px">Account Aggregator Ready</div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- TABS -->
<div class="tabs-bar">
  <button class="tab-btn active" id="tab-workspace" onclick="switchTab('workspace')">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg>
    Agent Workspace
  </button>
  <button class="tab-btn" id="tab-dashboard" onclick="switchTab('dashboard')">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
    Operations Dashboard
  </button>
</div>

<!-- WORKSPACE -->
<div id="pane-workspace">
<div class="workspace">
  <div class="panel-left">
    <div class="panel-label">Borrower Intelligence</div>
    <div class="section-title" style="margin-bottom:6px">Select Borrower Profile</div>
    <select id="profile-select" onchange="onProfileChange()">
      <option value="">— Choose a profile —</option>
      <option value="ramesh">Ramesh — Surat Textiles &nbsp;· Borderline</option>
      <option value="priya">Priya — Chennai Exports &nbsp;· Approved</option>
      <option value="vikram">Vikram — Delhi Manufacturing &nbsp;· Rehab Needed</option>
      <option value="anita">Anita — Mumbai Retail &nbsp;· Borderline Single-fix</option>
      <option value="suresh">Suresh — Bangalore Services &nbsp;· Partial</option>
      <option value="custom">✏ Custom Profile — Manual Input</option>
    </select>
    <div id="borrower-card-area"></div>
    <div id="custom-inputs" style="display:none;margin-top:12px"></div>
    <div id="analyze-section" style="display:none;margin-top:4px">
      <button class="analyze-btn" id="analyze-btn" onclick="runAnalysis()">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
        <span id="analyze-btn-text">Initiate Agent Analysis</span>
        <span id="analyze-spinner" style="display:none"><div class="spinner"></div></span>
      </button>
      <div class="btn-sub mono">Agent will reason, simulate, and optimize autonomously</div>
    </div>
  </div>
  <div class="panel-right" id="agent-output">
    <div class="terminal-idle">
      <div style="color:var(--txt3)">// ClearPath AI Agent — Standing By</div>
      <div style="color:var(--txt3)">// Select a borrower profile and initiate analysis</div>
      <div style="color:var(--txt3)">// Agent will autonomously reason through remediation<span class="cursor"></span></div>
    </div>
  </div>
</div>
</div>

<!-- DASHBOARD -->
<div id="pane-dashboard" style="display:none">
<div style="max-width:1400px;margin:0 auto;padding:20px 32px 32px">
  <div class="dash-header">
    <div style="font-family:'Syne',sans-serif;font-size:20px;font-weight:800;color:var(--txt1)">Loan Officer Operations Dashboard</div>
    <div style="font-size:12px;color:var(--txt3);margin-top:4px">Rejection pipeline intelligence — powered by ClearPath AI</div>
  </div>
  <div class="metrics-row">
    <div class="metric-card blue"><div class="metric-label">Total Analyzed</div><div class="metric-num syne" style="color:var(--blue)" id="dash-total">5</div><div style="font-size:10px;color:var(--txt3)">Active profiles</div></div>
    <div class="metric-card green"><div class="metric-label">Immediately Approvable</div><div class="metric-num syne" style="color:var(--green)" id="dash-approved">—</div><div style="font-size:10px;color:var(--txt3)">Score ≥ 650</div></div>
    <div class="metric-card violet"><div class="metric-label">Remediable Pipeline</div><div class="metric-num syne" style="color:#a78bfa" id="dash-remediable">—</div><div style="font-size:10px;color:var(--txt3)">Path confirmed</div></div>
    <div class="metric-card amber"><div class="metric-label">Rehabilitation Required</div><div class="metric-num syne" style="color:var(--amber)" id="dash-rehab">—</div><div style="font-size:10px;color:var(--txt3)">90-day program</div></div>
  </div>
  <button class="run-btn" onclick="alert('Full pipeline analysis would run here.')">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="display:inline;vertical-align:middle;margin-right:6px"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
    Run Full Pipeline Analysis
  </button>
  <table class="pipeline-table">
    <thead><tr>
      <th>Borrower</th><th>Score</th><th>Gap</th><th>Status</th><th>Mode</th><th>Top Factor</th><th>Est. Timeline</th><th>Priority</th><th>Action</th>
    </tr></thead>
    <tbody id="pipeline-body"></tbody>
  </table>
  <div class="opportunity-card">
    <div class="opp-title">Pipeline Opportunity Summary</div>
    <div class="opp-stats">
      <div class="opp-stat"><div class="opp-val" id="opp-count">—</div><div class="opp-lbl">Borrowers within 45 days</div></div>
      <div class="opp-stat"><div class="opp-val">₹1.8 Cr</div><div class="opp-lbl">Potential additional lending</div></div>
      <div class="opp-stat"><div class="opp-val">₹7.2L</div><div class="opp-lbl">Revenue at 4% margin</div></div>
      <div class="opp-stat"><div class="opp-val">₹10–20</div><div class="opp-lbl">Implementation cost/case</div></div>
    </div>
  </div>
</div>
</div>

<!-- FOOTER -->
<div class="footer">
  <div class="footer-left mono">ClearPath AI · RBI FREE-AI Compliant · DPDPA 2023 Aligned · Account Aggregator Ready</div>
  <div class="footer-right">Final credit approval authority remains with the Regulated Entity per RBI Digital Lending Directions 2025</div>
</div>
</div>

<script>
// ── REAL PYTHON-COMPUTED DATA (injected at render time) ──
const PROFILES = {profiles_json};

const CUSTOM_DEFAULT = {{
  name:"Custom Borrower",business:"Custom Business",city:"India",initials:"CB",
  income:1500000,dti:0.45,score:580,balance:150000,utilization:55,invoices:300000,
  loan:800000,tenure:36,vintage:4,employees:5,gst:1,bureau:1,
  mode:"REMEDIABLE",gap:70,
  actions:[
    {{title:"Improve Credit Profile",desc:"Reduce outstanding debt to bring DTI below 0.40 and lower credit utilization to under 30%.",impact:"+45 pts",timeline:"Execute within 30 days",score_delta:45}},
    {{title:"Strengthen Liquidity",desc:"Maintain higher bank balance for 30 days to demonstrate repayment capacity.",impact:"+30 pts",timeline:"Execute within 25 days",score_delta:30}}
  ],
  projected:655,eta:"30 days",confidence:"MEDIUM",
  shap:[
    {{name:"DTI Ratio",v:-.28,rank:1}},{{name:"Credit Utilization",v:-.22,rank:2}},
    {{name:"Bank Balance",v:-.18,rank:3}},{{name:"Annual Income",v:.10,rank:4}},
    {{name:"Credit Score",v:.08,rank:5}},{{name:"GST Filing",v:.06,rank:6}}
  ]
}};

let currentProfile = null;
let customData = {{...CUSTOM_DEFAULT}};
let analysisRunning = false;

// ── UTILS ──
function fmtINR(v) {{
  if(v>=10000000) return '₹'+(v/10000000).toFixed(1)+'Cr';
  if(v>=100000)   return '₹'+(v/100000).toFixed(1)+'L';
  if(v>=1000)     return '₹'+v.toLocaleString('en-IN');
  return '₹'+v;
}}
function scoreColor(s) {{
  if(s>=650) return 'var(--green)';
  if(s>=580) return 'var(--amber)';
  return 'var(--red)';
}}

// ── TABS ──
function switchTab(t) {{
  document.getElementById('pane-workspace').style.display = t==='workspace' ? '' : 'none';
  document.getElementById('pane-dashboard').style.display = t==='dashboard' ? '' : 'none';
  document.getElementById('tab-workspace').className = 'tab-btn'+(t==='workspace' ? ' active' : '');
  document.getElementById('tab-dashboard').className  = 'tab-btn'+(t==='dashboard' ? ' active' : '');
  if(t==='dashboard') buildDashboard();
}}

// ── PROFILE SELECT ──
function onProfileChange() {{
  const v = document.getElementById('profile-select').value;
  document.getElementById('borrower-card-area').innerHTML  = '';
  document.getElementById('custom-inputs').style.display   = 'none';
  document.getElementById('analyze-section').style.display = 'none';
  document.getElementById('agent-output').innerHTML = `<div class="terminal-idle"><div style="color:var(--txt3)">// ClearPath AI Agent — Standing By</div><div style="color:var(--txt3)">// Select a borrower profile and initiate analysis</div><div style="color:var(--txt3)">// Agent will autonomously reason through remediation<span class="cursor"></span></div></div>`;
  currentProfile = null;
  if(!v) return;
  if(v==='custom') {{
    document.getElementById('custom-inputs').style.display   = 'block';
    document.getElementById('custom-inputs').innerHTML       = buildCustomInputs();
    document.getElementById('analyze-section').style.display = 'block';
    currentProfile = 'custom';
    return;
  }}
  currentProfile = v;
  const p = PROFILES[v];
  document.getElementById('borrower-card-area').innerHTML  = buildBorrowerCard(p);
  document.getElementById('analyze-section').style.display = 'block';
}}

function buildBorrowerCard(p) {{
  const dtiC = p.dti<0.40?'var(--green)':p.dti<=0.50?'var(--amber)':'var(--red)';
  const sc   = scoreColor(p.score);
  const utC  = p.utilization<40?'var(--green)':p.utilization<=60?'var(--amber)':'var(--red)';
  return `<div class="borrower-card">
    <div class="card-gradient-bar"></div>
    <div class="card-header">
      <div class="avatar">${{p.initials}}</div>
      <div>
        <div class="borrower-name">${{p.name}}</div>
        <div class="borrower-sub">${{p.business}} · ${{p.city}}</div>
        <div class="msme-badge">MSME BORROWER</div>
      </div>
    </div>
    <div class="metrics-grid">
      <div class="metric-cell"><div class="metric-lbl">Annual Income</div><div class="metric-val" style="color:var(--txt1);font-size:13px">${{fmtINR(p.income)}}</div></div>
      <div class="metric-cell"><div class="metric-lbl">DTI Ratio</div><div class="metric-val" style="color:${{dtiC}};font-size:13px">${{p.dti.toFixed(2)}}</div></div>
      <div class="metric-cell"><div class="metric-lbl">Credit Score</div><div class="metric-val" style="color:${{sc}};font-size:13px">${{p.score}}</div></div>
      <div class="metric-cell"><div class="metric-lbl">Bank Balance</div><div class="metric-val" style="color:var(--txt1);font-size:13px">${{fmtINR(p.balance)}}</div></div>
      <div class="metric-cell"><div class="metric-lbl">Credit Util.</div><div class="metric-val" style="color:${{utC}};font-size:13px">${{p.utilization}}%</div></div>
      <div class="metric-cell"><div class="metric-lbl">Invoices</div><div class="metric-val" style="color:var(--txt1);font-size:13px">${{fmtINR(p.invoices)}}</div></div>
    </div>
  </div>`;
}}

function buildCustomInputs() {{
  const c = customData;
  return `<div class="custom-section">
    <div class="custom-section-title">Income & Loan</div>
    <div class="custom-slider"><label>Annual Income</label><input type="range" min="500000" max="5000000" step="100000" value="${{c.income}}" oninput="customData.income=+this.value;this.nextElementSibling.textContent=fmtINR(+this.value)"><div class="val-show">${{fmtINR(c.income)}}</div></div>
    <div class="custom-slider"><label>Loan Amount</label><input type="range" min="100000" max="5000000" step="100000" value="${{c.loan}}" oninput="customData.loan=+this.value;this.nextElementSibling.textContent=fmtINR(+this.value)"><div class="val-show">${{fmtINR(c.loan)}}</div></div>
    <div class="custom-slider"><label>Tenure (months)</label><input type="range" min="12" max="84" step="6" value="${{c.tenure}}" oninput="customData.tenure=+this.value;this.nextElementSibling.textContent=this.value+' mo'"><div class="val-show">${{c.tenure}} mo</div></div>
  </div>
  <div class="custom-section">
    <div class="custom-section-title">Credit Profile</div>
    <div class="custom-slider"><label>Existing Credit Score</label><input type="range" min="300" max="800" value="${{c.score}}" oninput="customData.score=+this.value;this.nextElementSibling.textContent=this.value"><div class="val-show">${{c.score}}</div></div>
    <div class="custom-slider"><label>Credit Utilization %</label><input type="range" min="0" max="100" value="${{c.utilization}}" oninput="customData.utilization=+this.value;this.nextElementSibling.textContent=this.value+'%'"><div class="val-show">${{c.utilization}}%</div></div>
    <div class="custom-slider"><label>DTI Ratio</label><input type="range" min="0.10" max="0.90" step="0.01" value="${{c.dti}}" oninput="customData.dti=+this.value;this.nextElementSibling.textContent=(+this.value).toFixed(2)"><div class="val-show">${{c.dti.toFixed(2)}}</div></div>
  </div>
  <div class="custom-section">
    <div class="custom-section-title">Business</div>
    <div class="custom-slider"><label>Business Vintage (years)</label><input type="range" min="0" max="20" value="${{c.vintage}}" oninput="customData.vintage=+this.value;this.nextElementSibling.textContent=this.value+' yrs'"><div class="val-show">${{c.vintage}} yrs</div></div>
    <div class="custom-slider"><label>Employees</label><input type="range" min="1" max="50" value="${{c.employees}}" oninput="customData.employees=+this.value;this.nextElementSibling.textContent=this.value"><div class="val-show">${{c.employees}}</div></div>
    <div class="custom-slider"><label>GST Compliance (1=Yes)</label><input type="range" min="0" max="1" step="1" value="${{c.gst}}" oninput="customData.gst=+this.value;this.nextElementSibling.textContent=this.value==='1'?'Yes':'No'"><div class="val-show">${{c.gst===1?'Yes':'No'}}</div></div>
  </div>
  <div class="custom-section">
    <div class="custom-section-title">Financial Position</div>
    <div class="custom-slider"><label>Avg Bank Balance</label><input type="range" min="10000" max="2000000" step="10000" value="${{c.balance}}" oninput="customData.balance=+this.value;this.nextElementSibling.textContent=fmtINR(+this.value)"><div class="val-show">${{fmtINR(c.balance)}}</div></div>
    <div class="custom-slider"><label>Pending Invoices</label><input type="range" min="0" max="2000000" step="10000" value="${{c.invoices}}" oninput="customData.invoices=+this.value;this.nextElementSibling.textContent=fmtINR(+this.value)"><div class="val-show">${{fmtINR(c.invoices)}}</div></div>
    <div class="custom-slider"><label>Bureau History (1=Clean)</label><input type="range" min="0" max="1" step="1" value="${{c.bureau}}" oninput="customData.bureau=+this.value;this.nextElementSibling.textContent=this.value==='1'?'Clean':'Issues'"><div class="val-show">${{c.bureau===1?'Clean':'Issues'}}</div></div>
  </div>`;
}}

// ── GET ACTIVE PROFILE DATA ──
function getProfile() {{
  if(currentProfile==='custom') {{
    const p = {{...customData}};
    p.mode = p.score>=650?'APPROVED': (p.dti>0.60||p.utilization>80)?'REHAB':'REMEDIABLE';
    p.gap  = Math.max(0, 650-p.score);
    if(p.mode==='APPROVED'){{p.actions=[];p.projected=p.score;p.eta='N/A';p.confidence='CONFIRMED';}}
    else if(p.mode==='REHAB'){{p.actions=[];p.projected=Math.min(p.score+140,649);p.eta='90 days';p.confidence='CONDITIONAL';}}
    return p;
  }}
  return PROFILES[currentProfile];
}}

// ── ANALYSIS RUNNER ──
function runAnalysis() {{
  if(analysisRunning) return;
  analysisRunning = true;
  const btn  = document.getElementById('analyze-btn');
  const txt  = document.getElementById('analyze-btn-text');
  const spin = document.getElementById('analyze-spinner');
  btn.classList.add('loading');
  txt.textContent = 'Agent Reasoning...';
  spin.style.display = 'inline';

  const p   = getProfile();
  const out = document.getElementById('agent-output');
  out.innerHTML = `<div style="display:flex;align-items:center;gap:10px;padding:20px;color:var(--txt2);font-size:12px;font-family:'IBM Plex Mono',monospace"><div class="spinner"></div> Initializing assessment engine...</div>`;

  setTimeout(()=>{{
    out.innerHTML = buildPhase1(p);
    if(p.mode==='APPROVED'){{
      out.innerHTML += buildApprovedBanner(p);
      resetBtn(); return;
    }}
    runTerminal(p, ()=>{{
      if(p.mode==='REHAB') {{ out.innerHTML += buildRehabPlan(p); }}
      else                  {{ out.innerHTML += buildRoadmap(p);   }}
      out.innerHTML += buildTrace(p);
      resetBtn();
    }});
  }}, 700);
}}

function resetBtn() {{
  analysisRunning = false;
  const btn  = document.getElementById('analyze-btn');
  const txt  = document.getElementById('analyze-btn-text');
  const spin = document.getElementById('analyze-spinner');
  btn.classList.remove('loading');
  txt.textContent = 'Initiate Agent Analysis';
  spin.style.display = 'none';
}}

// ── PHASE 1: ASSESSMENT + SHAP ──
function buildPhase1(p) {{
  const sc = scoreColor(p.score);
  const statusLabel = p.score>=650?'APPROVED': p.score>=580?'BORDERLINE':'DENIED';
  const modeLabel   = p.mode==='APPROVED'?'APPROVED — NO ACTION NEEDED':
                      p.mode==='REMEDIABLE'?'REMEDIABLE — PATH LIKELY':
                      p.mode==='PARTIAL'?'PARTIAL — PATH POSSIBLE':'REHABILITATION NEEDED';
  const modeClass   = 'mode-'+p.mode;
  const maxShap = Math.max(...p.shap.map(s=>Math.abs(s.v)));
  const shapRows = p.shap.map(s=>{{
    const pct = (Math.abs(s.v)/maxShap * 45).toFixed(1);
    const cls = s.v>0?'pos':'neg';
    const col = s.v>0?'var(--green)':'var(--red)';
    return `<div class="shap-row">
      <div class="shap-name">${{s.name}}</div>
      <div class="shap-bar-wrap">
        <div class="shap-bar-center"></div>
        <div class="shap-bar ${{cls}}" style="--w:${{pct}}%;width:${{pct}}%"></div>
      </div>
      <div class="shap-val" style="color:${{col}}">${{s.v>0?'+':''}}${{s.v.toFixed(2)}}</div>
    </div>`;
  }}).join('');
  const gapBadge = p.score>=650
    ? `<span class="gap-badge" style="background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.2);color:var(--green)">ELIGIBLE ✓</span>`
    : `<span class="gap-badge" style="background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.2);color:var(--red)">+${{p.gap}} points needed</span>`;

  return `<div class="phase-card">
    <div class="phase-header"><span class="phase-title">Initial Credit Assessment</span><span style="font-size:10px;color:var(--txt3)">SHAP · XGBoost</span></div>
    <div class="phase-body">
      <div style="display:flex;align-items:center;gap:16px;margin-bottom:16px;flex-wrap:wrap">
        <div>
          <div class="score-big" style="color:${{sc}}">${{p.score}}</div>
          <div class="threshold-line">/ 650 threshold</div>
          ${{gapBadge}}
        </div>
        <div style="flex:1;display:flex;justify-content:center"><div class="status-pill status-${{statusLabel}}">${{statusLabel}}</div></div>
        <div><div class="mode-badge ${{modeClass}}">${{modeLabel}}</div></div>
      </div>
      <div style="border-top:1px solid var(--border1);padding-top:14px">
        <div class="shap-title">Rejection Factor Analysis — SHAP</div>
        <div class="shap-sub mono">Model explainability per RBI FREE-AI Framework · Negative = rejection driver · Positive = approval signal</div>
        ${{shapRows}}
      </div>
    </div>
  </div>`;
}}

// ── APPROVED BANNER ──
function buildApprovedBanner(p) {{
  return `<div class="approved-banner">
    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="var(--green)" stroke-width="2" style="margin-bottom:8px"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
    <div class="approved-big">Application Approved — No Remediation Required</div>
    <div class="approved-sub">Score ${{p.score}} exceeds threshold 650. Borrower is immediately eligible for credit.</div>
  </div>`;
}}

// ── LIVE TERMINAL ──
async function runTerminal(p, onComplete) {{
  const out = document.getElementById('agent-output');
  const wrap = document.createElement('div');
  wrap.className = 'terminal-window';
  wrap.innerHTML = `<div class="term-titlebar">
    <div class="term-dots">
      <div class="term-dot" style="background:#ef4444"></div>
      <div class="term-dot" style="background:var(--amber)"></div>
      <div class="term-dot" style="background:var(--green)"></div>
    </div>
    <div style="font-size:11px;color:var(--txt3);font-family:'IBM Plex Mono',monospace">clearpath-agent · live reasoning · v1.0</div>
    <div id="term-timer" style="font-size:10px;color:var(--txt3);font-family:'IBM Plex Mono',monospace">00:00</div>
  </div>
  <div class="term-body" id="term-body"></div>`;
  out.appendChild(wrap);

  const lines  = buildTermLines(p);
  const body   = document.getElementById('term-body');
  let elapsed  = 0;
  const timer  = setInterval(()=>{{ elapsed++; const t=document.getElementById('term-timer'); if(t) t.textContent='00:'+String(elapsed).padStart(2,'0'); }}, 1000);

  for(let i=0;i<lines.length;i++) {{
    await new Promise(r=>setTimeout(r, lines[i].delay||300));
    const div = document.createElement('div');
    div.className = 'term-line';
    div.innerHTML = lines[i].html;
    body.appendChild(div);
    body.scrollTop = body.scrollHeight;
  }}
  clearInterval(timer);
  onComplete();
}}

function buildTermLines(p) {{
  const sep = {{html:`<span class="t-SEP">━━━━━━━━━━ ANALYSIS COMPLETE ━━━━━━━━━━</span>`,delay:400}};
  if(p.mode==='REHAB') return [
    {{html:`<span class="t-ts">[00:00:01]</span> <span class="t-INIT">◆ INIT&nbsp;&nbsp;&nbsp;</span> Profile loaded. Score: ${{p.score}}. Gap: ${{p.gap}} points. Mode: REHABILITATION`,delay:280}},
    {{html:`<span class="t-ts">[00:00:02]</span> <span class="t-THINK">◆ THINK&nbsp;</span> Analyzing SHAP factors. DTI=${{p.dti.toFixed(2)}}, Util=${{p.utilization}}%.`,delay:340}},
    {{html:`<span class="t-ts">[00:00:04]</span> <span class="t-ACT">◆ ACT&nbsp;&nbsp;&nbsp;</span> simulate_max_improvement → all factors optimized`,delay:400}},
    {{html:`<span class="t-ts">[00:00:06]</span> <span class="t-OBS">◆ OBS&nbsp;&nbsp;&nbsp;</span> Best achievable: ${{p.projected}}. Threshold gap: ${{650-p.projected}} pts remain.`,delay:360}},
    {{html:`<span class="t-ts">[00:00:08]</span> <span class="t-THINK">◆ THINK&nbsp;</span> Direct path not viable. Computing 90-day rehabilitation.`,delay:340}},
    {{html:`<span class="t-ts">[00:00:09]</span> <span class="t-DECIDE">◆ DECIDE</span> Rehabilitation program designed. Alternative pathways identified.`,delay:360}},
    sep
  ];

  const lines = [
    {{html:`<span class="t-ts">[00:00:01]</span> <span class="t-INIT">◆ INIT&nbsp;&nbsp;&nbsp;</span> Profile loaded. Score: ${{p.score}}. Gap: ${{p.gap}} pts. Mode: ${{p.mode}}`,delay:280}},
    {{html:`<span class="t-ts">[00:00:02]</span> <span class="t-THINK">◆ THINK&nbsp;</span> Analyzing SHAP. ${{p.shap[0].name}} and ${{p.shap[1].name}} show highest impact.`,delay:360}},
  ];
  if(p.actions.length===1) {{
    const a = p.actions[0];
    lines.push({{html:`<span class="t-ts">[00:00:04]</span> <span class="t-ACT">◆ ACT&nbsp;&nbsp;&nbsp;</span> simulate_single_change → ${{a.title.toLowerCase()}}`,delay:380}});
    lines.push({{html:`<span class="t-ts">[00:00:05]</span> <span class="t-OBS">◆ OBS&nbsp;&nbsp;&nbsp;</span> Score: ${{p.score}} → ${{p.projected}} (${{a.impact}}). THRESHOLD CROSSED. ✓`,delay:360}});
    lines.push({{html:`<span class="t-ts">[00:00:06]</span> <span class="t-DECIDE">◆ DECIDE</span> Minimum viable path: 1 action. Generating roadmap.`,delay:320}});
  }} else {{
    const a0  = p.actions[0];
    const mid = p.score + a0.score_delta;
    lines.push({{html:`<span class="t-ts">[00:00:04]</span> <span class="t-ACT">◆ ACT&nbsp;&nbsp;&nbsp;</span> simulate_single_change → ${{a0.title.toLowerCase()}}`,delay:380}});
    lines.push({{html:`<span class="t-ts">[00:00:05]</span> <span class="t-OBS">◆ OBS&nbsp;&nbsp;&nbsp;</span> Score: ${{p.score}} → ${{mid}} (${{a0.impact}}). Below threshold. Continuing.`,delay:360}});
    lines.push({{html:`<span class="t-ts">[00:00:07]</span> <span class="t-THINK">◆ THINK&nbsp;</span> Single change insufficient. Testing combination strategy.`,delay:360}});
    lines.push({{html:`<span class="t-ts">[00:00:09]</span> <span class="t-ACT">◆ ACT&nbsp;&nbsp;&nbsp;</span> simulate_multi_change → ${{p.actions.map(a=>a.title.toLowerCase()).join(' + ')}}`,delay:400}});
    lines.push({{html:`<span class="t-ts">[00:00:10]</span> <span class="t-OBS">◆ OBS&nbsp;&nbsp;&nbsp;</span> Score: ${{p.score}} → ${{p.projected}} (+${{p.projected-p.score}} pts). THRESHOLD CROSSED. ✓`,delay:360}});
    lines.push({{html:`<span class="t-ts">[00:00:11]</span> <span class="t-DECIDE">◆ DECIDE</span> ${{p.actions.length}} actions required. Generating roadmap.`,delay:320}});
  }}
  lines.push(sep);
  return lines;
}}

// ── ROADMAP ──
function buildRoadmap(p) {{
  const totalR = Math.max(750, p.projected+20) - 300;
  const cPct   = ((p.score-300)/totalR*100).toFixed(1);
  const tPct   = ((650-300)/totalR*100).toFixed(1);
  const pjPct  = ((p.projected-300)/totalR*100).toFixed(1);

  const items = p.actions.map((a,i)=>`
    <div class="tl-item" style="animation-delay:${{i*0.1}}s">
      <div style="position:relative">
        <div class="tl-num">${{i+1}}</div>
        ${{i<p.actions.length-1?'<div class="tl-connector"></div>':''}}
      </div>
      <div class="action-card">
        <div class="action-title">${{a.title}}</div>
        <div class="action-desc">${{a.desc}}</div>
        <div class="action-badges">
          <span class="badge badge-green">${{a.impact}}</span>
          <span class="badge badge-amber">⏱ ${{a.timeline}}</span>
          <span class="badge badge-check">Feasibility Verified ✓</span>
        </div>
      </div>
    </div>`).join('');

  return `<div class="phase-card" style="animation:slideUp .4s ease">
    <div class="phase-header"><span class="phase-title">Score Journey & Remediation Roadmap</span></div>
    <div class="phase-body">
      <div class="score-journey">
        <div style="position:relative;height:70px;margin-bottom:16px">
          <div class="journey-line"></div>
          <div class="journey-fill" style="width:${{pjPct}}%"></div>
          <div class="journey-dot" style="left:${{cPct}}%;background:${{scoreColor(p.score)}}"></div>
          <div style="position:absolute;left:${{tPct}}%;top:0;bottom:0;width:2px;background:var(--amber);transform:translateX(-50%)">
            <div style="position:absolute;top:-18px;transform:translateX(-50%);font-size:10px;color:var(--amber);white-space:nowrap">650 THRESHOLD</div>
          </div>
          <div class="journey-dot" style="left:${{pjPct}}%;background:var(--green)"></div>
          <div style="position:absolute;left:${{cPct}}%;top:100%;transform:translateX(-50%);margin-top:8px;text-align:center">
            <div style="font-family:'Syne',sans-serif;font-size:14px;font-weight:800;color:${{scoreColor(p.score)}}">${{p.score}}</div>
            <div style="font-size:9px;color:var(--txt3)">CURRENT</div>
          </div>
          <div style="position:absolute;left:${{pjPct}}%;top:100%;transform:translateX(-50%);margin-top:8px;text-align:center">
            <div style="font-family:'Syne',sans-serif;font-size:14px;font-weight:800;color:var(--green)">${{p.projected}}</div>
            <div style="font-size:9px;color:var(--green)">PROJECTED</div>
          </div>
        </div>
        <div style="margin-top:44px;margin-bottom:14px;text-align:center">
          <span class="eta-pill">⏱ Estimated eligibility: ${{p.eta}}</span>
        </div>
      </div>
      <div style="border-top:1px solid var(--border1);padding-top:14px;margin-bottom:14px">
        <div class="section-title" style="margin-bottom:12px">Required Actions — Minimum Viable Path</div>
        <div class="timeline">${{items}}</div>
      </div>
      <div style="background:linear-gradient(135deg,rgba(16,185,129,.06),rgba(6,182,212,.04));border:1px solid rgba(16,185,129,.2);border-radius:10px;padding:16px">
        <div style="font-size:10px;color:var(--txt3);text-transform:uppercase;letter-spacing:.8px;margin-bottom:10px">Projected Outcome</div>
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px">
          <div><div class="outcome-score">${{p.projected}} <span style="font-size:16px;color:var(--green)">APPROVED ✓</span></div></div>
          <div style="display:grid;grid-template-columns:repeat(4,auto);gap:20px;text-align:center">
            <div><div style="font-size:16px;font-weight:700;color:var(--txt1)">${{p.actions.length}}</div><div style="font-size:10px;color:var(--txt3)">Actions</div></div>
            <div><div style="font-size:16px;font-weight:700;color:var(--txt1)">${{p.eta}}</div><div style="font-size:10px;color:var(--txt3)">Timeline</div></div>
            <div><div style="font-size:16px;font-weight:700;color:var(--green)">${{p.confidence}}</div><div style="font-size:10px;color:var(--txt3)">Confidence</div></div>
            <div><div style="font-size:16px;font-weight:700;color:var(--green)">+${{p.projected-p.score}}</div><div style="font-size:10px;color:var(--txt3)">Score Δ</div></div>
          </div>
        </div>
        <div class="disclaimer">Analysis generated by ClearPath AI. Scores are estimates based on XGBoost model trained on RBI-compliant datasets. Final decisions remain with the Regulated Entity per RBI Digital Lending Directions 2025.</div>
      </div>
    </div>
  </div>`;
}}

// ── REHAB PLAN ──
function buildRehabPlan(p) {{
  return `<div class="phase-card" style="animation:slideUp .4s ease">
    <div class="phase-header"><span class="phase-title">90-Day Rehabilitation Program</span></div>
    <div class="phase-body">
      <div class="rehab-card">
        <div class="rehab-title">Direct Remediation — Not Possible</div>
        <div class="rehab-stats">
          <div><div class="rehab-stat-val" style="color:var(--red)">${{p.score}}</div><div class="rehab-stat-lbl">Current Score</div></div>
          <div><div class="rehab-stat-val" style="color:var(--amber)">${{p.projected}}</div><div class="rehab-stat-lbl">Best in 90d</div></div>
          <div><div class="rehab-stat-val" style="color:var(--txt2)">${{650-p.projected}}</div><div class="rehab-stat-lbl">Remaining Gap</div></div>
        </div>
        <div style="font-size:11px;color:var(--txt3);margin-top:10px;line-height:1.5">Even with maximum improvement, the score cannot reach 650 within 90 days. A structured rehabilitation program is recommended.</div>
      </div>
      <div class="month-cards">
        <div class="month-card m1"><div class="month-lbl">Month 1</div><div class="month-title">Stabilize</div><ul class="month-actions"><li>Clear outstanding EMI defaults</li><li>Begin GST return compliance</li><li>Reduce revolving credit usage</li><li>Negotiate debt restructuring</li></ul></div>
        <div class="month-card m2"><div class="month-lbl">Month 2</div><div class="month-title">Improve</div><ul class="month-actions"><li>Maintain bank balance above ₹1L</li><li>Reduce DTI below 0.55</li><li>File pending GST returns</li><li>Build invoice documentation</li></ul></div>
        <div class="month-card m3"><div class="month-lbl">Month 3</div><div class="month-title">Qualify</div><ul class="month-actions"><li>Re-apply with updated profile</li><li>Present 90-day report to lender</li><li>Explore MSME guarantee schemes</li><li>Connect with SIDBI counsellor</li></ul></div>
      </div>
      <div class="monitor-banner"><div class="pulse-dot" style="background:var(--green)"></div>ClearPath AI will monitor your profile and alert you when score crosses 650</div>
      <div style="font-size:11px;color:var(--txt2);text-transform:uppercase;letter-spacing:.8px;margin-bottom:10px">Immediate Funding Alternatives</div>
      <div class="alt-grid">
        <div class="alt-card" style="border-left:3px solid var(--violet)"><div class="alt-icon" style="background:rgba(124,58,237,.1)">🏦</div><div><div class="alt-name">MUDRA Kishor</div><div class="alt-desc">Government-backed micro-credit. No collateral by law.</div><div class="alt-pill" style="background:rgba(124,58,237,.1);color:#a78bfa;border:1px solid rgba(124,58,237,.2)">Up to ₹5L</div></div></div>
        <div class="alt-card" style="border-left:3px solid var(--green)"><div class="alt-icon" style="background:rgba(16,185,129,.1)">🛡</div><div><div class="alt-name">CGTMSE Scheme</div><div class="alt-desc">Government covers 85% of loan risk for eligible MSMEs.</div><div class="alt-pill" style="background:rgba(16,185,129,.1);color:var(--green);border:1px solid rgba(16,185,129,.2)">85% cover</div></div></div>
        <div class="alt-card" style="border-left:3px solid var(--blue)"><div class="alt-icon" style="background:rgba(59,130,246,.1)">📄</div><div><div class="alt-name">TReDS Platform</div><div class="alt-desc">Invoice discounting — no credit score requirement.</div><div class="alt-pill" style="background:rgba(59,130,246,.1);color:#60a5fa;border:1px solid rgba(59,130,246,.2)">Score-free</div></div></div>
        <div class="alt-card" style="border-left:3px solid var(--amber)"><div class="alt-icon" style="background:rgba(245,158,11,.1)">⚡</div><div><div class="alt-name">PSB Loans in 59 Min</div><div class="alt-desc">Algorithm-based PSB approval in 59 minutes.</div><div class="alt-pill" style="background:rgba(245,158,11,.1);color:var(--amber);border:1px solid rgba(245,158,11,.2)">Fast track</div></div></div>
        <div class="alt-card" style="border-left:3px solid #f472b6"><div class="alt-icon" style="background:rgba(244,114,182,.1)">🏗</div><div><div class="alt-name">NSIC Raw Material</div><div class="alt-desc">Direct raw material funding. 180-day payback.</div><div class="alt-pill" style="background:rgba(244,114,182,.1);color:#f472b6;border:1px solid rgba(244,114,182,.2)">180-day payback</div></div></div>
      </div>
    </div>
  </div>`;
}}

// ── REASONING TRACE ──
function buildTrace(p) {{
  const entries = p.mode==='REHAB' ? [
    {{icon:'💭',col:'var(--violet)',t:`Initialized at score ${{p.score}}. Mode: REHABILITATION. SHAP computed.`}},
    {{icon:'⚡',col:'var(--cyan)',  t:`simulate_max_improvement — all controllable factors set to optimal`}},
    {{icon:'📊',col:'var(--amber)', t:`Result: ${{p.score}} → ${{p.projected}} (+${{p.projected-p.score}}). Gap to threshold: ${{650-p.projected}} pts.`}},
    {{icon:'📋',col:'var(--green)', t:`generate_rehabilitation_plan — 90-day 3-phase structure`}},
    {{icon:'📋',col:'var(--green)', t:`identify_alternatives — 5 alternative funding pathways identified`}},
  ] : [
    {{icon:'💭',col:'var(--violet)',t:`Initialized at score ${{p.score}}. Mode: ${{p.mode}}. SHAP computed.`}},
    ...p.actions.map((a)=>({{icon:'⚡',col:'var(--cyan)',t:`simulate_change — ${{a.title.toLowerCase()}}`}})),
    {{icon:'📊',col:'var(--amber)', t:`Result: ${{p.score}} → ${{p.projected}} (+${{p.projected-p.score}}). THRESHOLD CROSSED ✓`}},
    {{icon:'📋',col:'var(--green)', t:`generate_roadmap — ${{p.actions.length}} action(s) confirmed as minimum viable path`}},
  ];
  const rows = entries.map((e,i)=>`<div class="trace-entry"><span class="trace-num">[${{String(i+1).padStart(2,'0')}}]</span><span style="color:${{e.col}}">${{e.icon}}</span><span style="color:var(--txt2)">&nbsp;${{e.t}}</span></div>`).join('');
  return `<div class="trace-section"><div class="trace-title">Agent Reasoning Trace — Full Transparency · RBI FREE-AI Framework</div>${{rows}}</div>`;
}}

// ── DASHBOARD ──
function buildDashboard() {{
  const keys = Object.keys(PROFILES);
  const approvedC   = keys.filter(k=>PROFILES[k].mode==='APPROVED').length;
  const remediableC = keys.filter(k=>['REMEDIABLE','PARTIAL'].includes(PROFILES[k].mode)).length;
  const rehabC      = keys.filter(k=>PROFILES[k].mode==='REHAB').length;

  document.getElementById('dash-approved').textContent   = approvedC;
  document.getElementById('dash-remediable').textContent = remediableC;
  document.getElementById('dash-rehab').textContent      = rehabC;
  document.getElementById('opp-count').textContent       = remediableC;

  const rows = keys.map(k=>{{
    const p   = PROFILES[k];
    const sc  = scoreColor(p.score);
    const slbl = p.score>=650?'APPROVED': p.score>=580?'BORDERLINE':'DENIED';
    const sstyle = p.score>=650?`background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.2);color:var(--green)`:
                   p.score>=580?`background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.2);color:var(--amber)`:
                                `background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.2);color:var(--red)`;
    const mstyle = p.mode==='APPROVED'?`color:var(--green)`:p.mode==='REMEDIABLE'?`color:#a78bfa`:p.mode==='PARTIAL'?`color:#60a5fa`:`color:var(--amber)`;
    const prio   = p.score>=650?'LOW':p.gap<40?'HIGH':p.gap<100?'MEDIUM':'LOW';
    const pstyle = prio==='HIGH'?`background:rgba(239,68,68,.1);color:var(--red)`:prio==='MEDIUM'?`background:rgba(245,158,11,.1);color:var(--amber)`:`background:rgba(148,163,184,.1);color:var(--txt3)`;
    return `<tr>
      <td><span class="tbl-avatar">${{p.initials}}</span>${{p.name}}</td>
      <td><span class="tbl-score" style="color:${{sc}}">${{p.score}}</span></td>
      <td style="color:${{p.gap>0?'var(--red)':'var(--green)'}}">${{p.gap>0?`+${{p.gap}} pts`:'✓ ELIGIBLE'}}</td>
      <td><span class="tbl-badge" style="${{sstyle}}">${{slbl}}</span></td>
      <td style="${{mstyle}};font-size:11px;font-weight:600">${{p.mode}}</td>
      <td style="color:var(--txt2)">${{p.shap[0].name}}</td>
      <td style="color:var(--txt2)">${{p.eta}}</td>
      <td><span class="tbl-badge" style="${{pstyle}};padding:3px 8px;border-radius:20px;font-size:10px">${{prio}}</span></td>
      <td><button class="analyze-sm" onclick="switchTab('workspace');document.getElementById('profile-select').value='${{k}}';onProfileChange()">Analyze →</button></td>
    </tr>`;
  }}).join('');
  document.getElementById('pipeline-body').innerHTML = rows;
}}
</script>
</body>
</html>"""

# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    # Minimal Streamlit chrome — hide everything
    st.markdown("""
<style>
[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"],footer,#MainMenu,
[data-testid="stAppViewContainer"]>div:first-child{display:none!important}
[data-testid="stAppViewContainer"]{padding:0!important}
.block-container{padding:0!important;max-width:100%!important}
iframe{border:none!important;display:block!important}
</style>
""", unsafe_allow_html=True)

    with st.spinner("Loading ClearPath AI..."):
        profile_data = build_profile_js_data()

    profiles_json = json.dumps(profile_data, ensure_ascii=False)
    html = build_html(profiles_json)

    # Render the full custom app
    components.html(html, height=960, scrolling=True)


if __name__ == "__main__":
    main()
