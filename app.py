
import html
import sqlite3
from pathlib import Path
from urllib.parse import quote

import streamlit as st
import pandas as pd

from utils.config import get_config_value
from utils.backend import (
    BackendError,
    BackendConfigurationError,
    create_backend_client
)
from agent.sales_agent import analyze_merchant

from database.db import (
    initialize_database,
    get_all_merchants,
    get_merchant,
    create_merchant,
    get_ai_analysis,
    get_dashboard_stats,
    get_activity_logs,
    get_meetings,
    get_available_demo_slots,
    get_followups,
    get_escalations
)

BASE_DIR = Path(__file__).resolve().parent

# ==============================
# PAGE CONFIGURATION
# ==============================

st.set_page_config(
    page_title="MerchantWin AI",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded"
)

DATA_UNAVAILABLE = object()

try:
    BACKEND_CLIENT = create_backend_client()
    DATA_BACKEND_ERROR = None
except BackendConfigurationError as error:
    BACKEND_CLIENT = None
    DATA_BACKEND_ERROR = str(error)

if BACKEND_CLIENT is None and DATA_BACKEND_ERROR is None:
    try:
        initialize_database()
    except (OSError, sqlite3.Error):
        DATA_BACKEND_ERROR = (
            "The local SQLite database could not be initialized. "
            "Check database permissions and the configured database path."
        )

# Load custom CSS
css_path = BASE_DIR / "assets" / "style.css"

if css_path.exists():
    st.markdown(
        f"<style>{css_path.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True
    )


# ==============================
# HELPER FUNCTIONS
# ==============================

def data_access(local_callback, remote_callback):
    if DATA_BACKEND_ERROR:
        st.error(DATA_BACKEND_ERROR)
        return DATA_UNAVAILABLE
    try:
        if BACKEND_CLIENT is not None:
            return remote_callback()
        return local_callback()
    except BackendError as error:
        st.error(str(error))
    except sqlite3.Error:
        st.error(
            "The local SQLite database could not complete this request. "
            "Check the database path and permissions."
        )
    return DATA_UNAVAILABLE


def show_brand():
    st.markdown(
        """
        <div class="brand-logo">
            Merchant<span>Win AI</span>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption(
        "From Leads to Meetings, Autonomously."
    )


def show_hero(title, description):
    st.markdown(
        f"""
        <div class="hero">
            <h2>{title}</h2>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def voice_assistant():

    st.subheader("🎙️ AI Voice Assistant")

    st.write(
        "Have a real-time voice conversation in English, Hindi, "
        "or any other language enabled for this ElevenLabs agent."
    )

    st.warning(
        "Hackathon prototype disclaimer: use synthetic business information "
        "only. This is an independent demo and not an official Paytm service."
    )

    agent_id = get_config_value("ELEVENLABS_AGENT_ID")

    if not agent_id:
        st.error(
            "Voice assistant is not configured. "
            "Set ELEVENLABS_AGENT_ID in Streamlit Secrets or .env."
        )
        return

    safe_agent_id = html.escape(agent_id, quote=True)
    conversation_url = (
        "https://elevenlabs.io/app/talk-to?agent_id="
        + quote(agent_id, safe="")
    )
    widget_html = f"""
        <div style="width: 100%; min-height: 560px; position: relative;">
            <script
                src="https://unpkg.com/@elevenlabs/convai-widget-embed"
                async
                type="text/javascript">
            </script>
            <elevenlabs-convai
                agent-id="{safe_agent_id}">
            </elevenlabs-convai>
        </div>
        """
    st.iframe(
        widget_html,
        height=580,
        alt="ElevenLabs multilingual voice assistant"
    )

    st.caption(
        "Use the ElevenLabs voice button to start or end a conversation. "
        "Allow microphone access when prompted; microphone access requires "
        "HTTPS or localhost. If the embedded browser blocks it, use the "
        "direct link below."
    )
    st.link_button(
        "Open the voice assistant directly",
        conversation_url
    )
    st.caption(
        "Direct access requires the existing ElevenLabs agent to allow "
        "public access. The agent ID is public; no API keys are sent "
        "to the browser."
    )
# ==============================
# MERCHANT PORTAL
# ==============================

def merchant_portal():

    show_brand()

    show_hero(
        "Smarter Payments. Better Business.",
        "Discover the right digital payment solution "
        "for your business with our AI assistant."
    )

    st.subheader("Explore Payment Solutions")

    col1, col2, col3 = st.columns(3)

    products = [
        (
            col1,
            "📱",
            "QR Payments",
            "Accept supported digital payments "
            "with a convenient QR solution."
        ),
        (
            col2,
            "🔊",
            "Soundbox",
            "Receive audio notifications for "
            "supported digital payments."
        ),
        (
            col3,
            "💳",
            "POS Machine",
            "Accept supported card payments "
            "and offer more payment options."
        )
    ]

    for col, icon, name, description in products:

        with col:

            st.markdown(
                f"""
                <div class="product-card">
                    <div class="product-icon">
                        {icon}
                    </div>
                    <h3>{name}</h3>
                    <p>{description}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.divider()

    st.subheader("Register Your Interest")

    st.write(
        "Tell us about your business. "
        "Our AI teammate will help you "
        "discover suitable payment solutions."
    )

    with st.form("merchant_enquiry"):

        c1, c2 = st.columns(2)

        with c1:

            owner_name = st.text_input(
                "Owner Name"
            )

            business_name = st.text_input(
                "Business Name"
            )

            business_type = st.selectbox(
                "Business Type",
                [
                    "Retail Store",
                    "Grocery Store",
                    "Restaurant",
                    "Cafe",
                    "Pharmacy",
                    "Salon",
                    "Bakery",
                    "Electronics Store",
                    "Clothing Store",
                    "Other"
                ]
            )

            city = st.text_input("City")

            monthly_revenue = st.number_input(
                "Estimated Monthly Revenue (₹)",
                min_value=0,
                value=100000,
                step=10000
            )

        with c2:

            daily_transactions = st.number_input(
                "Daily Transactions",
                min_value=0,
                value=50
            )

            payment_method = st.selectbox(
                "Current Payment Method",
                [
                    "Cash Only",
                    "Cash and UPI",
                    "UPI",
                    "Cash and Card",
                    "Cash, UPI and Card"
                ]
            )

            interested_product = st.selectbox(
                "Interested Product",
                [
                    "QR Code",
                    "Soundbox",
                    "POS Machine",
                    "Undecided"
                ]
            )

            interest_level = st.selectbox(
                "Interest Level",
                ["High", "Medium", "Low"]
            )

            preferred_language = st.selectbox(
                "Preferred Language",
                ["English", "Hindi", "Hinglish"]
            )

        pain_point = st.text_area(
            "What payment-related problem "
            "are you facing?"
        )

        consent = st.checkbox(
            "I agree to AI-assisted communication "
            "regarding this enquiry."
        )

        submitted = st.form_submit_button(
            "Submit Enquiry",
            width="stretch"
        )

        if submitted:

            if not all([
                owner_name.strip(),
                business_name.strip(),
                city.strip()
            ]):

                st.error(
                    "Please complete all required fields."
                )

            elif not consent:

                st.warning(
                    "Consent is required to proceed "
                    "with AI-assisted communication."
                )

            else:

                data = {
                    "owner_name": owner_name.strip(),
                    "business_name": business_name.strip(),
                    "business_type": business_type,
                    "city": city.strip(),
                    "monthly_revenue": monthly_revenue,
                    "daily_transactions": daily_transactions,
                    "payment_method": payment_method,
                    "interested_product": interested_product,
                    "interest_level": interest_level,
                    "preferred_language": preferred_language,
                    "pain_point": pain_point,
                    "consent": consent
                }

                lead_id = data_access(
                    lambda: create_merchant(data),
                    lambda: BACKEND_CLIENT.post(
                        "/merchants",
                        data
                    )
                )

                if lead_id is not DATA_UNAVAILABLE:
                    st.session_state["merchant_lead_id"] = lead_id
                    st.success(
                        "Your enquiry has been registered!"
                    )
                    st.info(f"Your Lead ID: {lead_id}")

    st.divider()

    if st.session_state.get("merchant_lead_id"):

        st.caption(
            "Registered merchant: "
            + st.session_state["merchant_lead_id"]
        )

    voice_assistant()


# ==============================
# SALES DASHBOARD
# ==============================

def sales_dashboard():

    show_brand()

    show_hero(
        "Meet Your Autonomous Sales Teammate",
        "Qualify merchants, understand their needs "
        "and turn enquiries into sales opportunities."
    )

    stats = data_access(
        get_dashboard_stats,
        lambda: BACKEND_CLIENT.get("/dashboard/stats")
    )
    if stats is DATA_UNAVAILABLE:
        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Merchants",
        stats["total_merchants"]
    )

    c2.metric(
        "Qualified Leads",
        stats["qualified_leads"]
    )

    c3.metric(
        "High Priority Leads",
        stats["high_priority"]
    )

    c4.metric(
        "Meetings Booked",
        stats["meetings_booked"]
    )

    c5, c6 = st.columns(2)

    c5.metric(
        "Pending Follow-ups",
        stats["pending_followups"]
    )

    c6.metric(
        "Human Escalations",
        stats["pending_escalations"]
    )

    st.divider()

    merchant_records = data_access(
        get_all_merchants,
        lambda: BACKEND_CLIENT.get("/merchants")
    )
    if merchant_records is DATA_UNAVAILABLE:
        return
    df = pd.DataFrame(merchant_records)

    left, right = st.columns(2)

    with left:

        st.subheader("Merchant Acquisition Pipeline")

        if not df.empty:

            pipeline = df["status"].value_counts()

            st.bar_chart(pipeline)

    with right:

        st.subheader("Product Interest")

        if not df.empty:

            product_interest = (
                df["interested_product"].value_counts()
            )

            st.bar_chart(product_interest)

    left, right = st.columns(2)

    with left:

        st.subheader("Merchant Distribution")

        if not df.empty:

            st.bar_chart(
                df["city"].value_counts()
            )

    with right:

        st.subheader("Preferred Languages")

        if not df.empty:

            st.bar_chart(
                df["preferred_language"].value_counts()
            )

    st.divider()

    st.subheader("Recent Merchant Enquiries")

    if not df.empty:

        columns = [
            "lead_id",
            "business_name",
            "business_type",
            "city",
            "interested_product",
            "status"
        ]

        st.dataframe(
            df[columns].head(10),
            width="stretch",
            hide_index=True
        )

    st.subheader("Recent AI Activity")

    activity_records = data_access(
        get_activity_logs,
        lambda: BACKEND_CLIENT.get("/activity-logs")
    )
    if activity_records is DATA_UNAVAILABLE:
        return
    logs = pd.DataFrame(activity_records)

    if logs.empty:

        st.info("No agent activities recorded yet.")

    else:

        st.dataframe(
            logs.head(10),
            width="stretch",
            hide_index=True
        )


# ==============================
# MERCHANT CRM
# ==============================

def merchant_crm():

    st.title("Merchant CRM")

    st.caption(
        "Manage and explore all merchant leads."
    )

    merchant_records = data_access(
        get_all_merchants,
        lambda: BACKEND_CLIENT.get("/merchants")
    )
    if merchant_records is DATA_UNAVAILABLE:
        return
    df = pd.DataFrame(merchant_records)

    if df.empty:
        st.info("No merchant records found.")
        return

    c1, c2, c3 = st.columns(3)

    with c1:

        search = st.text_input(
            "Search Merchant"
        )

    with c2:

        status = st.selectbox(
            "Filter Status",
            ["All"] + sorted(
                df["status"].dropna().unique().tolist()
            )
        )

    with c3:

        product = st.selectbox(
            "Filter Product",
            ["All"] + sorted(
                df["interested_product"]
                .dropna().unique().tolist()
            )
        )

    filtered = df.copy()

    if search:

        filtered = filtered[
            filtered["business_name"].str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )
            |
            filtered["owner_name"].str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )
            |
            filtered["lead_id"].str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )
        ]

    if status != "All":

        filtered = filtered[
            filtered["status"] == status
        ]

    if product != "All":

        filtered = filtered[
            filtered["interested_product"] == product
        ]

    st.write(
        f"Showing {len(filtered)} merchant records"
    )

    columns = [
        "lead_id",
        "business_name",
        "owner_name",
        "city",
        "interested_product",
        "interest_level",
        "lead_score",
        "status",
        "next_action"
    ]

    st.dataframe(
        filtered[columns],
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download Filtered Merchants",
        filtered.to_csv(index=False),
        "merchant_records.csv",
        "text/csv"
    )

    st.divider()

    st.subheader("Merchant Profile")

    selected = st.selectbox(
        "Select Merchant",
        df["lead_id"].tolist(),
        format_func=lambda lead_id: (
            lead_id + " - " +
            df.loc[
                df["lead_id"] == lead_id,
                "business_name"
            ].iloc[0]
        )
    )

    merchant = data_access(
        lambda: get_merchant(selected),
        lambda: BACKEND_CLIENT.get(
            "/merchants/" + quote(selected, safe="")
        )
    )
    if merchant is DATA_UNAVAILABLE or merchant is None:
        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Monthly Revenue",
        f"₹{merchant['monthly_revenue'] or 0:,.0f}"
    )

    c2.metric(
        "Daily Transactions",
        merchant["daily_transactions"] or 0
    )

    c3.metric(
        "Lead Score",
        merchant["lead_score"]
        if merchant["lead_score"] is not None
        else "Not analyzed"
    )

    st.write(
        "**Business:**", merchant["business_name"]
    )

    st.write(
        "**Payment Method:**", merchant["payment_method"]
    )

    st.write(
        "**Pain Point:**", merchant["pain_point"]
    )

    st.write(
        "**Interested Product:**",
        merchant["interested_product"]
    )

    st.write(
        "**Preferred Language:**",
        merchant["preferred_language"]
    )

    st.write(
        "**Next Action:**", merchant["next_action"]
    )

    if not merchant["consent"]:

        st.warning(
            "Do Not Contact — Merchant has not "
            "provided communication consent."
        )


# ==============================
# MEETINGS
# ==============================

def meetings_page():

    st.title("Meetings")

    meeting_records = data_access(
        get_meetings,
        lambda: BACKEND_CLIENT.get("/meetings")
    )
    if meeting_records is DATA_UNAVAILABLE:
        return
    df = pd.DataFrame(meeting_records)

    st.metric("Total Meetings", len(df))

    if df.empty:

        st.info(
            "No meetings booked yet. "
            "Bookings will appear here after "
            "the AI agent executes its tools."
        )

    else:

        st.dataframe(
            df,
            width="stretch",
            hide_index=True
        )

    st.subheader("Available Demo Slots")

    slot_records = data_access(
        get_available_demo_slots,
        lambda: BACKEND_CLIENT.get("/demo-slots")
    )
    if slot_records is DATA_UNAVAILABLE:
        return
    slots = pd.DataFrame(slot_records)

    st.dataframe(
        slots,
        width="stretch",
        hide_index=True
    )


# ==============================
# FOLLOW-UPS
# ==============================

def followups_page():

    st.title("Intelligent Follow-ups")

    followup_records = data_access(
        get_followups,
        lambda: BACKEND_CLIENT.get("/follow-ups")
    )
    if followup_records is DATA_UNAVAILABLE:
        return
    df = pd.DataFrame(followup_records)

    if df.empty:

        st.info("No follow-up tasks created yet.")

    else:

        st.dataframe(
            df,
            width="stretch",
            hide_index=True
        )


# ==============================
# ACTIVITY LOGS
# ==============================

def activity_page():

    st.title("AI Activity Logs")

    st.caption(
        "Monitor agent actions and execution results."
    )

    activity_records = data_access(
        get_activity_logs,
        lambda: BACKEND_CLIENT.get("/activity-logs")
    )
    if activity_records is DATA_UNAVAILABLE:
        return
    logs = pd.DataFrame(activity_records)

    if logs.empty:

        st.info("No activity logs available yet.")

    else:

        st.dataframe(
            logs,
            width="stretch",
            hide_index=True
        )


# ==============================
# HUMAN ESCALATIONS
# ==============================

def escalation_page():

    st.title("Human Escalations")

    escalation_records = data_access(
        get_escalations,
        lambda: BACKEND_CLIENT.get("/escalations")
    )
    if escalation_records is DATA_UNAVAILABLE:
        return
    df = pd.DataFrame(escalation_records)

    if df.empty:

        st.success("No escalations recorded.")

    else:

        st.dataframe(
            df,
            width="stretch",
            hide_index=True
        )


# ==============================
# SIDEBAR NAVIGATION
# ==============================


# ==============================
# AI INTELLIGENCE PAGE
# ==============================

def ai_intelligence_page():

    st.title("AI Lead Intelligence")

    st.caption(
        "Gemini-powered merchant qualification "
        "and autonomous sales planning."
    )

    show_hero(
        "Intelligent Merchant Acquisition",
        "Understand merchant requirements, "
        "prioritize opportunities and identify "
        "the next best sales action."
    )

    merchants = data_access(
        get_all_merchants,
        lambda: BACKEND_CLIENT.get("/merchants")
    )
    if merchants is DATA_UNAVAILABLE:
        return

    eligible_merchants = [
        m for m in merchants
        if m["consent"]
        and m["status"] not in [
            "Do Not Contact",
            "Meeting Booked"
        ]
    ]

    if not eligible_merchants:

        st.warning("No eligible merchants found.")
        return

    merchant_map = {
        m["lead_id"]: m
        for m in eligible_merchants
    }

    selected_id = st.selectbox(
        "Select Merchant for AI Analysis",
        list(merchant_map.keys()),
        format_func=lambda lead_id: (
            lead_id + " - " +
            merchant_map[lead_id]["business_name"]
        )
    )

    merchant = merchant_map[selected_id]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Business Type",
        merchant["business_type"]
    )

    c2.metric(
        "Interest Level",
        merchant["interest_level"]
    )

    c3.metric(
        "Current Status",
        merchant["status"]
    )

    with st.expander("View Merchant Profile"):

        st.json(merchant)

    analysis_cache = st.session_state.setdefault(
        "ai_analysis_results",
        {}
    )
    persisted_result = data_access(
        lambda: get_ai_analysis(selected_id),
        lambda: BACKEND_CLIENT.get(
            "/ai-analyses/" + quote(selected_id, safe="")
        )
    )
    if persisted_result is DATA_UNAVAILABLE:
        return

    if persisted_result is not None:
        analysis_cache[selected_id] = persisted_result

    analysis_error = None

    if st.button(
        "Analyze Merchant with AI",
        width="stretch"
    ):

        with st.spinner(
            "Gemini is analyzing merchant requirements..."
        ):

            generated_result = data_access(
                lambda: analyze_merchant(selected_id),
                lambda: BACKEND_CLIENT.post(
                    "/tools/analyze-lead",
                    {"lead_id": selected_id}
                )
            )

        if generated_result is DATA_UNAVAILABLE:
            return
        if generated_result["success"]:
            analysis_cache[selected_id] = generated_result
        else:
            analysis_error = generated_result["error"]

    if analysis_error:
        st.error(analysis_error)

    result = analysis_cache.get(selected_id)

    if not result:
        return

    if result["lead_id"] != selected_id:
        return

    analysis = result["analysis"]

    st.divider()

    st.subheader("AI Analysis Results")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Lead Score",
        f"{result['score']}/100"
    )

    c2.metric(
        "Priority",
        result["priority"]
    )

    c3.metric(
        "Qualification Status",
        result["status"]
    )

    st.caption(
        "The lead score uses the existing scoring rules; product "
        "recommendation, reasoning and next action come from Gemini."
    )

    st.progress(result["score"] / 100)

    if result["priority"] == "High":

        st.success("High-priority sales opportunity")

    elif result["priority"] == "Medium":

        st.warning("Medium-priority sales opportunity")

    else:

        st.info("Low-priority sales opportunity")

    left, right = st.columns(2)

    with left:

        st.subheader("Recommended Product")

        st.info(
            analysis["recommended_product"]
        )

        st.subheader("AI Reasoning")

        st.write(analysis["reasoning"])

        st.subheader("Merchant Challenges")

        for challenge in analysis[
            "merchant_challenges"
        ]:

            st.write("- " + challenge)

    with right:

        st.subheader("Next Best Action")

        st.success(analysis["next_action"])

        st.subheader("Personalized Sales Strategy")

        for strategy in analysis["sales_strategy"]:

            st.write("- " + strategy)

    st.divider()

    st.subheader("Personalized Conversation Opening")

    st.info(
        analysis["conversation_opening"]
    )

    with st.expander("Explainable Lead Scoring"):

        for reason in result["score_reasons"]:

            st.write("- " + reason)

    st.divider()

    if result["crm_verified"]:

        st.success(
            "CRM successfully updated and verified."
        )

    st.caption(
        "AI model: " + result["model"]
    )


with st.sidebar:

    st.markdown(
        """
        <h2 style="color:white;">
            Merchant<span style="color:#00BAF2;">
            Win AI</span>
        </h2>
        """,
        unsafe_allow_html=True
    )

    st.caption("Autonomous Sales Workspace")

    portal = st.radio(
        "Select Portal",
        ["Merchant Portal", "Sales Portal"]
    )

    st.divider()

    if portal == "Sales Portal":

        page = st.radio(
            "Workspace",
            [
                "Overview",
                "Merchant CRM",
                "AI Intelligence",
                "Voice Agent",
                "Meetings",
                "Follow-ups",
                "Activity Logs",
                "Human Escalations"
            ]
        )

    st.divider()

    if DATA_BACKEND_ERROR:
        st.error("Data service setup required")
    elif BACKEND_CLIENT is not None:
        st.caption("● Shared FastAPI data source configured")
    else:
        st.caption(
            "● Local SQLite demo mode; separate deployments do not sync"
        )

    st.caption(
        "Hackathon Prototype | Demo Mode"
    )


# ==============================
# PAGE ROUTING
# ==============================

if portal == "Merchant Portal":

    merchant_portal()

elif page == "Overview":

    sales_dashboard()

elif page == "Merchant CRM":

    merchant_crm()

elif page == "AI Intelligence":

    ai_intelligence_page()
elif page == "Voice Agent":

    show_brand()
    show_hero(
        "Your Multilingual Voice Teammate",
        "Talk with the MerchantWin AI agent in real time."
    )
    voice_assistant()

elif page == "Meetings":

    meetings_page()

elif page == "Follow-ups":

    followups_page()

elif page == "Activity Logs":

    activity_page()

elif page == "Human Escalations":

    escalation_page()
