import streamlit as st
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import numpy as np
from llm_client import evaluate_vendor

DOC_PATH = "onboarding_docs"

# -----------------------
# HELPER FUNCTIONS
# -----------------------
def extract_strengths_from_doc(doc_text: str) -> list:
    strengths = []
    doc_lower = doc_text.lower()
    if "iatf 16949" in doc_lower and "yes" in doc_text.lower():
        strengths.append("IATF 16949 Certified (Critical automotive quality standard)")
    if "iso 9001" in doc_lower and "yes" in doc_text.lower():
        strengths.append("ISO 9001 Quality Management Certified")
    if "iso 14001" in doc_lower and "yes" in doc_text.lower():
        strengths.append("ISO 14001 Environmental Management Certified")
    if "automotive oem experience: yes" in doc_lower:
        strengths.append("Has automotive OEM experience")
    if "years of automotive experience" in doc_lower:
        import re
        match = re.search(r'years of automotive experience:\s*(\d+)', doc_lower)
        if match:
            years = match.group(1)
            strengths.append(f"{years} years of automotive industry experience")
    if "profit trend" in doc_lower and "increasing" in doc_lower:
        strengths.append("Positive profit trend indicating financial stability")
    if "net worth positive: yes" in doc_lower:
        strengths.append("Positive net worth confirmed")
    if "pan available: yes" in doc_lower and "gst registered: yes" in doc_lower:
        strengths.append("All mandatory legal documents (PAN, GST) available")
    return strengths[:5]

def extract_concerns_from_doc(doc_text: str) -> list:
    concerns = []
    doc_lower = doc_text.lower()
    if "iatf 16949 certified: no" in doc_lower:
        concerns.append("Missing IATF 16949 certification (critical for automotive)")
    if "iso 45001 certified: no" in doc_lower:
        concerns.append("ISO 45001 Occupational Health & Safety not certified")
    if "legal disputes declared: yes" in doc_lower:
        concerns.append("Legal disputes declared - requires review")
    if "blacklisting history: yes" in doc_lower:
        concerns.append("Blacklisting history detected - high risk")
    if "pan available: no" in doc_lower or "pan available" not in doc_lower:
        concerns.append("PAN not available or not provided")
    if "gst registered: no" in doc_lower:
        concerns.append("Not GST registered")
    if "profit trend" in doc_lower and ("decreasing" in doc_lower or "declining" in doc_lower):
        concerns.append("Declining profit trend - financial risk")
    if "debt-to-equity ratio" in doc_lower:
        import re
        match = re.search(r'debt-to-equity ratio:\s*([\d.]+)', doc_lower)
        if match:
            ratio = float(match.group(1))
            if ratio > 1.0:
                concerns.append(f"High debt-to-equity ratio ({ratio}) indicates financial risk")
    if "partial" in doc_lower and ("industry 4.0" in doc_lower or "energy usage" in doc_lower):
        concerns.append("Partial compliance in some areas - needs improvement")
    if not concerns:
        concerns.append("No major concerns identified - vendor meets basic requirements")
    return concerns[:3]

# -----------------------
# PAGE CONFIG
# -----------------------
st.set_page_config(
    page_title="Vendor Onboarding Review",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -----------------------
# CUSTOM CSS — Modern Professional Theme
# -----------------------
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');

        /* ── Root Variables ── */
        :root {
            --primary:    #234FA2;
            --primary-dk: #1C3F82;
            --primary-xdk:#152F61;
            --primary-lt: #E6F1F8;
            --accent:     #0075BE;
            --orange:     #E07C3A;
            --orange-lt:  #FEF3EB;
            --white:      #FFFFFF;
            --gray-50:    #F8FAFC;
            --gray-100:   #F1F5F9;
            --gray-200:   #E2E8F0;
            --gray-500:   #64748B;
            --gray-700:   #334155;
            --green:      #16A34A;
            --green-lt:   #DCFCE7;
            --red:        #DC2626;
            --red-lt:     #FEE2E2;
            --amber:      #D97706;
            --amber-lt:   #FEF3C7;
            --radius:     10px;
            --shadow-sm:  0 1px 3px rgba(21,47,97,.08), 0 1px 2px rgba(21,47,97,.06);
            --shadow-md:  0 4px 16px rgba(21,47,97,.12), 0 2px 6px rgba(21,47,97,.08);
            --shadow-lg:  0 10px 40px rgba(21,47,97,.16);
        }

        /* ── Global Reset ── */
        html, body, [class*="css"] {
            font-family: 'DM Sans', sans-serif !important;
            color: var(--gray-700);
        }

        /* ── App Background ── */
        .stApp {
            background: linear-gradient(160deg, #EEF4FB 0%, #F8FAFC 60%, #FEF3EB22 100%);
        }

        /* ── Sidebar ── */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, var(--primary-xdk) 0%, var(--primary-dk) 50%, var(--primary) 100%) !important;
            border-right: none !important;
        }
        [data-testid="stSidebar"] * {
            color: #CBD5E1 !important;
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stMarkdown p {
            color: #E6F1F8 !important;
            font-weight: 600 !important;
        }
        [data-testid="stSidebar"] .stSelectbox select,
        [data-testid="stSidebar"] [data-baseweb="select"] {
            background: rgba(255,255,255,0.1) !important;
            border: 1px solid rgba(255,255,255,0.2) !important;
            color: white !important;
            border-radius: 8px !important;
        }
        [data-testid="stSidebar"] hr {
            border-color: rgba(255,255,255,0.15) !important;
        }
        [data-testid="stSidebar"] .stInfo {
            background: rgba(255,255,255,0.08) !important;
            border: 1px solid rgba(255,255,255,0.15) !important;
            border-radius: 8px !important;
        }
        [data-testid="stSidebar"] .stSuccess {
            background: rgba(22,163,74,0.25) !important;
            border: 1px solid rgba(22,163,74,0.5) !important;
        }

        /* ── Main Header ── */
        .app-header {
            background: linear-gradient(135deg, var(--primary-xdk) 0%, var(--primary) 60%, var(--accent) 100%);
            border-radius: 16px;
            padding: 32px 36px;
            margin-bottom: 28px;
            box-shadow: var(--shadow-lg);
            position: relative;
            overflow: hidden;
        }
        .app-header::before {
            content: '';
            position: absolute;
            top: -40px; right: -40px;
            width: 200px; height: 200px;
            background: radial-gradient(circle, rgba(255,255,255,0.08) 0%, transparent 70%);
            border-radius: 50%;
        }
        .app-header::after {
            content: '';
            position: absolute;
            bottom: -60px; left: 40%;
            width: 260px; height: 260px;
            background: radial-gradient(circle, rgba(0,117,190,0.2) 0%, transparent 70%);
            border-radius: 50%;
        }
        .app-header h1 {
            color: white !important;
            font-size: 28px !important;
            font-weight: 700 !important;
            letter-spacing: -0.5px !important;
            margin: 0 0 6px 0 !important;
        }
        .app-header p {
            color: #B8D0E8 !important;
            font-size: 14px !important;
            margin: 0 !important;
        }

        /* ── Cards / Panels ── */
        .card {
            background: var(--white);
            border-radius: var(--radius);
            padding: 22px 24px;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--gray-200);
            margin-bottom: 16px;
        }
        .card-title {
            font-size: 13px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            color: var(--gray-500);
            margin-bottom: 14px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .card-title::after {
            content: '';
            flex: 1;
            height: 1px;
            background: var(--gray-200);
        }

        /* ── Decision Banner ── */
        .decision-banner {
            border-radius: 12px;
            padding: 20px 26px;
            display: flex;
            align-items: center;
            gap: 16px;
            font-size: 20px;
            font-weight: 700;
            letter-spacing: -0.3px;
            box-shadow: var(--shadow-md);
        }
        .decision-approve {
            background: linear-gradient(135deg, var(--green-lt) 0%, #F0FDF4 100%);
            border: 1.5px solid #86EFAC;
            color: #15803D;
        }
        .decision-reject {
            background: linear-gradient(135deg, var(--red-lt) 0%, #FFF5F5 100%);
            border: 1.5px solid #FCA5A5;
            color: #B91C1C;
        }
        .decision-clarification {
            background: linear-gradient(135deg, var(--amber-lt) 0%, #FFFBEB 100%);
            border: 1.5px solid #FCD34D;
            color: #92400E;
        }
        .decision-icon {
            font-size: 32px;
            line-height: 1;
        }

        /* ── Score Ring ── */
        .score-panel {
            background: linear-gradient(135deg, var(--primary) 0%, var(--accent) 100%);
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            box-shadow: var(--shadow-md);
            color: white;
        }
        .score-label {
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: rgba(255,255,255,0.7);
            margin-bottom: 4px;
        }
        .score-value {
            font-size: 52px;
            font-weight: 700;
            line-height: 1;
            color: white;
            font-family: 'DM Mono', monospace;
        }
        .score-denom {
            font-size: 20px;
            font-weight: 400;
            color: rgba(255,255,255,0.6);
        }

        /* ── Mandatory Check Pills ── */
        .check-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 10px;
        }
        .check-pill {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 12px 14px;
            border-radius: 8px;
            font-size: 13px;
            font-weight: 500;
            border: 1px solid transparent;
        }
        .check-pill-yes {
            background: var(--green-lt);
            border-color: #BBF7D0;
            color: #15803D;
        }
        .check-pill-no {
            background: var(--red-lt);
            border-color: #FECACA;
            color: #B91C1C;
        }
        .check-pill-partial {
            background: var(--amber-lt);
            border-color: #FDE68A;
            color: #92400E;
        }
        .check-dot {
            width: 8px; height: 8px;
            border-radius: 50%;
            flex-shrink: 0;
        }
        .dot-yes { background: var(--green); }
        .dot-no  { background: var(--red); }
        .dot-partial { background: var(--amber); }

        /* ── Strengths & Concerns ── */
        .insight-item {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            padding: 10px 12px;
            border-radius: 8px;
            margin-bottom: 8px;
            font-size: 13.5px;
            line-height: 1.5;
        }
        .insight-strength {
            background: #F0FDF4;
            border-left: 3px solid var(--green);
            color: var(--gray-700);
        }
        .insight-concern {
            background: var(--orange-lt);
            border-left: 3px solid var(--orange);
            color: var(--gray-700);
        }
        .insight-icon { font-size: 15px; margin-top: 1px; flex-shrink: 0; }

        /* ── Section Headers ── */
        .section-header {
            font-size: 15px;
            font-weight: 700;
            color: var(--primary-dk);
            margin: 24px 0 14px 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .section-header span.badge {
            background: var(--primary-lt);
            color: var(--primary);
            font-size: 11px;
            font-weight: 600;
            padding: 2px 8px;
            border-radius: 20px;
        }

        /* ── Document Preview ── */
        .doc-preview {
            background: var(--primary-xdk);
            border-radius: 10px;
            padding: 18px 20px;
            font-family: 'DM Mono', monospace;
            font-size: 12px;
            color: #94C4E4;
            border: 1px solid rgba(255,255,255,0.08);
            line-height: 1.6;
            margin-bottom: 20px;
        }
        .doc-preview-header {
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            color: var(--orange);
            margin-bottom: 10px;
        }

        /* ── Divider ── */
        .styled-divider {
            height: 1px;
            background: linear-gradient(90deg, transparent, var(--gray-200), transparent);
            margin: 28px 0;
            border: none;
        }

        /* ── Chart wrapper ── */
        .chart-card {
            background: white;
            border-radius: 12px;
            padding: 20px;
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--gray-200);
        }
        .chart-title {
            font-size: 14px;
            font-weight: 700;
            color: var(--primary-dk);
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            gap: 6px;
        }

        /* ── Risk Summary ── */
        .risk-summary {
            border-radius: 8px;
            padding: 12px 16px;
            text-align: center;
            font-size: 13px;
            font-weight: 600;
            margin-top: 12px;
        }

        /* ── Button Override ── */
        .stButton > button {
            background: linear-gradient(135deg, var(--primary) 0%, var(--accent) 100%) !important;
            color: white !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 14px !important;
            padding: 10px 24px !important;
            box-shadow: 0 4px 14px rgba(35,79,162,0.35) !important;
            transition: all 0.2s ease !important;
        }
        .stButton > button:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 20px rgba(35,79,162,0.45) !important;
        }

        /* ── Streamlit overrides ── */
        [data-testid="stSpinner"] { color: var(--primary) !important; }
        .stInfo { background: var(--primary-lt) !important; border-color: var(--accent) !important; color: var(--primary-dk) !important; border-radius: 8px !important; }
        .stSuccess { background: var(--green-lt) !important; border-radius: 8px !important; }
        div[data-testid="metric-container"] { background: white; border-radius: 8px; padding: 12px; border: 1px solid var(--gray-200); }
        h1, h2, h3 { font-family: 'DM Sans', sans-serif !important; color: var(--primary-dk) !important; }

        /* Hide default streamlit title ── */
        .main-title-hide { display: none; }
    </style>
""", unsafe_allow_html=True)

# -----------------------
# APP HEADER
# -----------------------
st.markdown("""
    <div class="app-header">
        <h1>🧾 Vendor Onboarding Review</h1>
        <p>AI-assisted compliance &amp; risk evaluation — powered by LLM analysis</p>
    </div>
""", unsafe_allow_html=True)

# -----------------------
# SIDEBAR
# -----------------------
st.sidebar.markdown("""
    <div style="padding: 8px 0 20px 0;">
        <div style="font-size: 18px; font-weight: 700; color: white; letter-spacing: -0.3px;">📂 Vendor Submission</div>
        <div style="font-size: 12px; color: rgba(255,255,255,0.5); margin-top: 4px;">Select or upload a vendor file</div>
    </div>
""", unsafe_allow_html=True)

if os.path.exists(DOC_PATH):
    files = [f for f in os.listdir(DOC_PATH) if f.endswith(".txt")]
else:
    os.makedirs(DOC_PATH, exist_ok=True)
    files = []

if files:
    selected_file = st.sidebar.selectbox("Select Vendor File", files)
else:
    selected_file = None
    st.sidebar.info("No sample files found. Please upload a document.")

st.sidebar.markdown('<hr style="border-color:rgba(255,255,255,0.12);margin:16px 0"/>', unsafe_allow_html=True)
st.sidebar.markdown('<div style="font-size:13px;font-weight:700;color:white;margin-bottom:10px;">📤 Upload Document</div>', unsafe_allow_html=True)

uploaded_file = st.sidebar.file_uploader(
    "Upload vendor onboarding document",
    type=["txt"],
    help="Upload a .txt file containing vendor onboarding information"
)

# Handle document loading
if uploaded_file is not None:
    try:
        document_text = uploaded_file.read().decode("utf-8")
        vendor_name = uploaded_file.name.replace(".txt", "")
        st.sidebar.success(f"✅ Loaded: {vendor_name}")
    except Exception as e:
        st.sidebar.error(f"Error reading file: {str(e)}")
        document_text = None
elif selected_file:
    try:
        with open(os.path.join(DOC_PATH, selected_file), "r", encoding="utf-8") as f:
            document_text = f.read()
        vendor_name = selected_file.replace(".txt", "").replace("_", " ").title()
    except Exception as e:
        st.error(f"Error reading file: {str(e)}")
        document_text = None
else:
    document_text = None
    vendor_name = None

# Sidebar footer
st.sidebar.markdown("""
    <div style="position:absolute;bottom:20px;left:0;right:0;padding:0 16px;text-align:center;">
        <div style="font-size:11px;color:rgba(255,255,255,0.3);">Vendor Review Platform v2.0</div>
    </div>
""", unsafe_allow_html=True)

# -----------------------
# DOCUMENT PREVIEW
# -----------------------
if document_text:
    lines = document_text.split('\n')
    preview_lines = lines[:3]
    preview_text = '\n'.join(preview_lines)

    st.markdown(f"""
        <div class="doc-preview">
            <div class="doc-preview-header">📄 Document Preview — {vendor_name or 'Vendor'}</div>
            {preview_text}
        </div>
    """, unsafe_allow_html=True)

# -----------------------
# EVALUATE BUTTON
# -----------------------
if document_text:
    btn_col, _ = st.columns([1, 3])
    with btn_col:
        evaluate = st.button("🔍  Run AI Evaluation", type="primary", use_container_width=True)
else:
    evaluate = False

if not document_text:
    st.markdown("""
        <div style="text-align:center; padding: 60px 20px; color: #94A3B8;">
            <div style="font-size: 48px; margin-bottom: 16px;">📋</div>
            <div style="font-size: 18px; font-weight: 600; color: #64748B; margin-bottom: 8px;">No document selected</div>
            <div style="font-size: 14px;">Upload a vendor document or select an existing file from the sidebar to begin evaluation.</div>
        </div>
    """, unsafe_allow_html=True)

# -----------------------
# AI EVALUATION
# -----------------------
if document_text and evaluate:
    with st.spinner("🤖  Analysing vendor compliance and risk profile..."):
        evaluation_result = evaluate_vendor(document_text)

    if "error" in evaluation_result:
        st.error(f"⚠️ Error: {evaluation_result.get('error', 'Unknown error')}")
        if "raw_response" in evaluation_result:
            st.code(evaluation_result["raw_response"])
        st.stop()

    decision      = evaluation_result.get("decision", "Unknown")
    overall_score = evaluation_result.get("overall_score", 0)

    # ── Decision + Score row ──
    d_col, s_col = st.columns([3, 1])

    decision_map = {
        "Approve":       ("decision-approve",       "✅", "Approved for Onboarding"),
        "Reject":        ("decision-reject",         "❌", "Rejected"),
        "Clarification": ("decision-clarification",  "⚠️", "Requires Clarification"),
    }
    css_cls, icon, label = decision_map.get(decision, ("decision-clarification", "❓", decision))

    with d_col:
        st.markdown(f"""
            <div class="decision-banner {css_cls}">
                <span class="decision-icon">{icon}</span>
                <div>
                    <div style="font-size:13px;font-weight:500;opacity:0.75;margin-bottom:2px;">AI Recommendation</div>
                    <div>{label}</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

    with s_col:
        st.markdown(f"""
            <div class="score-panel">
                <div class="score-label">Compliance Score</div>
                <div class="score-value">{overall_score:.0f}<span class="score-denom">/100</span></div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown('<div class="styled-divider"></div>', unsafe_allow_html=True)

    # ── Mandatory Checks ──
    st.markdown('<div class="section-header">✅ Mandatory Compliance Checks</div>', unsafe_allow_html=True)
    mandatory_checks = evaluation_result.get("mandatory_checks", {})

    pills_html = '<div class="check-grid">'
    for check_name, status in mandatory_checks.items():
        if status == "Yes":
            pill_cls, dot_cls, icon_char = "check-pill-yes",     "dot-yes",     "✓"
        elif status == "No":
            pill_cls, dot_cls, icon_char = "check-pill-no",      "dot-no",      "✗"
        else:
            pill_cls, dot_cls, icon_char = "check-pill-partial",  "dot-partial", "~"
        pills_html += f"""
            <div class="check-pill {pill_cls}">
                <span class="check-dot {dot_cls}"></span>
                <span><strong>{icon_char}</strong> {check_name}</span>
            </div>"""
    pills_html += '</div>'
    st.markdown(pills_html, unsafe_allow_html=True)

    st.markdown('<div class="styled-divider"></div>', unsafe_allow_html=True)

    # ── Strengths & Concerns ──
    ins_col1, ins_col2 = st.columns(2)

    with ins_col1:
        st.markdown('<div class="section-header">💪 Key Strengths</div>', unsafe_allow_html=True)
        strengths = evaluation_result.get("key_strengths", [])
        if not strengths:
            strengths = extract_strengths_from_doc(document_text)
        if strengths:
            for s in strengths:
                st.markdown(f'<div class="insight-item insight-strength"><span class="insight-icon">✅</span>{s}</div>', unsafe_allow_html=True)
        else:
            st.info("No specific strengths identified")

    with ins_col2:
        st.markdown('<div class="section-header">⚠️ Key Concerns</div>', unsafe_allow_html=True)
        concerns = evaluation_result.get("key_concerns", [])
        if not concerns:
            concerns = extract_concerns_from_doc(document_text)
        if decision == "Approve" and concerns:
            concerns = [c for c in concerns if "no major concerns identified" not in c.lower()]
        if concerns:
            for c in concerns:
                st.markdown(f'<div class="insight-item insight-concern"><span class="insight-icon">⚠️</span>{c}</div>', unsafe_allow_html=True)
        else:
            st.success("No major concerns identified")

    st.markdown('<div class="styled-divider"></div>', unsafe_allow_html=True)

    # ── Charts ──
    chart_col1, chart_col2 = st.columns(2)

    # Palette constants
    C_PRIMARY   = "#234FA2"
    C_ACCENT    = "#0075BE"
    C_GREEN     = "#16A34A"
    C_AMBER     = "#D97706"
    C_RED       = "#DC2626"
    C_ORANGE    = "#E07C3A"
    C_BG        = "#F8FAFC"
    C_TEXT      = "#334155"
    C_GRID      = "#E2E8F0"

    # ── Compliance Bar Chart ──
    with chart_col1:
        st.markdown('<div class="chart-card"><div class="chart-title">📊 Compliance by Category</div>', unsafe_allow_html=True)
        compliance_scores = evaluation_result.get("compliance_scores", {})

        if not compliance_scores:
            st.warning("No compliance data available.")
        else:
            categories = list(compliance_scores.keys())
            scores     = list(compliance_scores.values())
            categories = [c.replace("Readiness", "").replace("Capability", "").strip() for c in categories]

            colors = [C_GREEN if s >= 80 else C_AMBER if s >= 60 else C_RED for s in scores]

            fig1, ax1 = plt.subplots(figsize=(6, max(3.5, len(categories) * 0.55)))
            fig1.patch.set_facecolor(C_BG)
            ax1.set_facecolor(C_BG)

            bars = ax1.barh(categories, scores, color=colors, alpha=0.88, height=0.55,
                            edgecolor='white', linewidth=0.8)

            # Background track
            ax1.barh(categories, [100]*len(categories), color='#E2E8F0', height=0.55,
                     zorder=0, edgecolor='white', linewidth=0.8)
            # Re-draw colored bars on top
            ax1.barh(categories, scores, color=colors, alpha=0.9, height=0.55,
                     edgecolor='white', linewidth=0.8, zorder=1)

            ax1.set_xlim(0, 110)
            ax1.set_xlabel('Score (%)', fontsize=10, color=C_TEXT)
            ax1.tick_params(colors=C_TEXT, labelsize=10)
            ax1.spines['top'].set_visible(False)
            ax1.spines['right'].set_visible(False)
            ax1.spines['left'].set_color(C_GRID)
            ax1.spines['bottom'].set_color(C_GRID)
            ax1.xaxis.set_tick_params(color=C_GRID)
            ax1.yaxis.set_tick_params(color=C_GRID)
            ax1.grid(axis='x', alpha=0.4, linestyle='--', color=C_GRID, zorder=0)

            for i, (bar, score) in enumerate(zip(bars, scores)):
                color = C_GREEN if score >= 80 else C_AMBER if score >= 60 else C_RED
                ax1.text(score + 2, i, f'{score:.0f}%', va='center',
                         fontweight='600', fontsize=10, color=color)

            # Legend
            legend_items = [
                mpatches.Patch(color=C_GREEN, label='Strong (≥80)'),
                mpatches.Patch(color=C_AMBER, label='Adequate (60–79)'),
                mpatches.Patch(color=C_RED,   label='Risk (<60)'),
            ]
            ax1.legend(handles=legend_items, fontsize=9, loc='lower right',
                       framealpha=0.9, edgecolor=C_GRID)

            plt.tight_layout()
            st.pyplot(fig1)
            plt.close()
        st.markdown('</div>', unsafe_allow_html=True)

    # ── Risk Radar ──
    with chart_col2:
        st.markdown('<div class="chart-card"><div class="chart-title">🎯 Risk Assessment Radar</div>', unsafe_allow_html=True)
        risk_factors = evaluation_result.get("risk_factors", {})

        if not risk_factors:
            st.warning("No risk data available.")
        else:
            risk_types  = list(risk_factors.keys())
            risk_values = list(risk_factors.values())

            angles = np.linspace(0, 2 * np.pi, len(risk_types), endpoint=False).tolist()
            angles += angles[:1]
            risk_plot = risk_values + [risk_values[0]]

            fig2, ax2 = plt.subplots(figsize=(6, 5.2), subplot_kw=dict(projection='polar'))
            fig2.patch.set_facecolor(C_BG)
            ax2.set_facecolor(C_BG)

            # Fill zones
            for level, color, alpha in [(10, C_RED, 0.04), (6, C_AMBER, 0.05), (3, C_GREEN, 0.06)]:
                z_vals = [level] * (len(risk_types) + 1)
                ax2.fill(angles, z_vals, color=color, alpha=alpha)

            ax2.plot(angles, risk_plot, 'o-', linewidth=2.2, color=C_ORANGE, zorder=5)
            ax2.fill(angles, risk_plot, alpha=0.22, color=C_ORANGE, zorder=4)
            ax2.scatter(angles[:-1], risk_values, s=55, color=C_ORANGE, zorder=6, edgecolors='white', linewidths=1.5)

            short_labels = [rt.replace('_risk', '').replace('_', '\n').title() for rt in risk_types]
            ax2.set_xticks(angles[:-1])
            ax2.set_xticklabels(short_labels, fontsize=9.5, color=C_TEXT, fontweight='500')
            ax2.set_ylim(0, 10)
            ax2.set_yticks([2, 5, 8])
            ax2.set_yticklabels(['Low', 'Med', 'High'], fontsize=8, color='#94A3B8')
            ax2.grid(True, alpha=0.3, color=C_GRID)
            ax2.spines['polar'].set_color(C_GRID)

            plt.tight_layout()
            st.pyplot(fig2)
            plt.close()

            # Risk summary pill
            avg_risk = sum(risk_values) / len(risk_values) if risk_values else 0
            if avg_risk < 3:
                r_label, r_bg, r_border, r_text = "Low Risk", "#DCFCE7", "#86EFAC", "#15803D"
            elif avg_risk < 6:
                r_label, r_bg, r_border, r_text = "Medium Risk", "#FEF3C7", "#FCD34D", "#92400E"
            else:
                r_label, r_bg, r_border, r_text = "High Risk", "#FEE2E2", "#FCA5A5", "#B91C1C"

            st.markdown(f"""
                <div class="risk-summary" style="background:{r_bg};border:1.5px solid {r_border};color:{r_text};">
                    Overall Risk Profile: <strong>{r_label}</strong>
                    &nbsp;·&nbsp; Average Score: <strong>{avg_risk:.1f} / 10</strong>
                </div>
            """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)