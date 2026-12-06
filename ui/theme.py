"""ScholarAI's single light theme and application shell styles."""
from __future__ import annotations

import streamlit as st

PRIMARY = "#4338CA"
PRIMARY_HOVER = "#3730A3"
SECONDARY = "#6366F1"
BACKGROUND = "#F8FAFC"
SURFACE = "#FFFFFF"
TEXT = "#0F172A"
MUTED = "#64748B"
BORDER = "#E2E8F0"
SUCCESS = "#16A34A"
WARNING = "#D97706"
ERROR = "#DC2626"


def apply_theme() -> None:
    st.markdown("""
    <style>
    :root { font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    .stApp { background: #F8FAFC; color: #0F172A; }
    .block-container { max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem; }
    h1, h2, h3, h4 { color: #0F172A; letter-spacing: -0.025em; }
    h1 { font-size: 1.9rem !important; font-weight: 690 !important; }
    h2 { font-size: 1.35rem !important; font-weight: 650 !important; }
    h3 { font-size: 1.05rem !important; font-weight: 650 !important; }
    p, li { line-height: 1.65; }
    [data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E2E8F0; }
    [data-testid="stSidebar"] > div { padding-top: 1.1rem; }
    [role="radiogroup"] { gap: .25rem; }
    [role="radiogroup"] label { border-radius: 8px; padding: .45rem .6rem; transition: background-color .12s ease; }
    [role="radiogroup"] label:hover { background: #F1F5F9; }
    button[kind="primary"] { background: #4338CA; border-color: #4338CA; }
    button[kind="primary"]:hover { background: #3730A3; border-color: #3730A3; }
    button, [data-testid="stBaseButton-secondary"] { border-radius: 8px; }
    input, textarea, [data-baseweb="select"] > div { border-radius: 8px !important; }
    [data-testid="stMetric"] { padding: .7rem 0; }
    [data-testid="stMetricValue"] { font-size: 1.5rem; font-weight: 650; }
    [data-testid="stMetricLabel"] { color: #64748B; }
    [data-testid="stExpander"] { border: 1px solid #E2E8F0; border-radius: 10px; background: #FFFFFF; }
    .brand-row { display:flex; align-items:center; gap:.65rem; padding:.5rem .3rem 1rem; }
    .brand-row img { width:36px;height:36px; }
    .brand-name { color:#0F172A;font-size:1.13rem;font-weight:720;letter-spacing:-.03em; }
    .brand-tagline { color:#64748B;font-size:.73rem;margin-top:.05rem; }
    .page-kicker { color:#4338CA;font-size:.73rem;font-weight:700;letter-spacing:.09em;text-transform:uppercase;margin-bottom:.3rem; }
    .page-description { color:#64748B;font-size:.98rem;margin-top:-.55rem;margin-bottom:1.2rem;max-width:850px; }
    .surface { background:#FFFFFF;border:1px solid #E2E8F0;border-radius:12px;padding:1rem 1.1rem; }
    .subtle { color:#64748B;font-size:.88rem; }
    .status-pill { display:inline-flex;align-items:center;gap:.4rem;border-radius:999px;padding:.28rem .6rem;background:#EEF2FF;color:#3730A3;font-size:.78rem;font-weight:600; }
    .citation-label { color:#4338CA;font-size:.83rem;font-weight:650; }
    @media(max-width: 760px) { .block-container { padding: 1rem .9rem 2rem; } h1 {font-size:1.55rem!important;} }
    </style>
    """, unsafe_allow_html=True)
