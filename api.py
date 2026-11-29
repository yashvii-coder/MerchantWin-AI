
import os
import secrets

from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    Depends,
    HTTPException
)

from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field, StrictBool

from database.db import (
    init_db,
    seed_demo_slots,
    get_merchant,
    get_dashboard_stats
)

from agent.sales_agent import analyze_merchant

from tools.sales_tools import (
    get_available_slots,
    book_meeting,
    verify_booking,
    schedule_followup,
    escalate_to_human,
    mark_do_not_contact,
    save_conversation
)


# ==============================
# ENVIRONMENT CONFIGURATION
# ==============================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

BACKEND_API_KEY = os.getenv("BACKEND_API_KEY")

if not BACKEND_API_KEY:
    raise RuntimeError(
        "BACKEND_API_KEY is missing from .env"
    )


# ==============================
# FASTAPI APPLICATION
# ==============================

app = FastAPI(
    title="MerchantWin AI API",
    description=(
        "Authenticated autonomous sales tools "
        "for the MerchantWin AI hackathon prototype."
    ),
    version="1.0.0"
)

init_db()
seed_demo_slots()


# ==============================
# API SECURITY
# ==============================

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def authenticate(
    api_key: str = Depends(api_key_header)
):

    if not api_key or not secrets.compare_digest(
        api_key,
        BACKEND_API_KEY
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key"
        )

    return True


# ==============================
# REQUEST MODELS
# ==============================

class LeadRequest(BaseModel):

    lead_id: str = Field(
        min_length=1,
        max_length=100
    )


class BookingRequest(LeadRequest):

    slot_id: str

    product: Literal[
        "QR Code",
        "Soundbox",
        "POS Machine"
    ]

    confirmed: StrictBool = False


class VerificationRequest(LeadRequest):

    meeting_id: str


class FollowupRequest(LeadRequest):

    followup_date: str

    reason: str = Field(
        min_length=1,
        max_length=1000
    )

    confirmed: StrictBool = False


class EscalationRequest(LeadRequest):

    reason: str = Field(
        min_length=1,
        max_length=1000
    )


class ConversationRequest(LeadRequest):

    summary: str = Field(
        min_length=1,
        max_length=5000
    )

    language: Literal[
        "English",
        "Hindi",
        "Hinglish"
    ]

    outcome: str = Field(
        min_length=1,
        max_length=1000
    )


# ==============================
# HEALTH CHECK
# ==============================

@app.get("/")
def home():

    return {
        "application": "MerchantWin AI",
        "status": "Running",
        "mode": "Hackathon Prototype"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ==============================
# MERCHANT DETAILS
# ==============================

@app.post(
    "/tools/get-merchant",
    dependencies=[Depends(authenticate)]
)
def merchant_details(request: LeadRequest):

    merchant = get_merchant(request.lead_id)

    if not merchant:

        return {
            "success": False,
            "error": "Merchant not found"
        }

    if (
        not merchant["consent"]
        or merchant["status"] == "Do Not Contact"
    ):

        return {
            "success": False,
            "error": "Merchant is marked Do Not Contact"
        }

    return {
        "success": True,
        "merchant": merchant
    }


# ==============================
# AI LEAD ANALYSIS
# ==============================

@app.post(
    "/tools/analyze-lead",
    dependencies=[Depends(authenticate)]
)
def analyze_lead(request: LeadRequest):

    return analyze_merchant(request.lead_id)


# ==============================
# AVAILABLE SLOTS
# ==============================

@app.post(
    "/tools/get-available-slots",
    dependencies=[Depends(authenticate)]
)
def available_slots(request: LeadRequest):

    return get_available_slots(
        request.lead_id
    )


# ==============================
# BOOK MEETING
# ==============================

@app.post(
    "/tools/book-meeting",
    dependencies=[Depends(authenticate)]
)
def meeting_booking(request: BookingRequest):

    return book_meeting(
        lead_id=request.lead_id,
        slot_id=request.slot_id,
        product=request.product,
        confirmed=request.confirmed
    )


# ==============================
# VERIFY BOOKING
# ==============================

@app.post(
    "/tools/verify-booking",
    dependencies=[Depends(authenticate)]
)
def booking_verification(
    request: VerificationRequest
):

    return verify_booking(
        lead_id=request.lead_id,
        meeting_id=request.meeting_id
    )


# ==============================
# SCHEDULE FOLLOW-UP
# ==============================

@app.post(
    "/tools/schedule-followup",
    dependencies=[Depends(authenticate)]
)
def followup_scheduling(
    request: FollowupRequest
):

    return schedule_followup(
        lead_id=request.lead_id,
        followup_date=request.followup_date,
        reason=request.reason,
        confirmed=request.confirmed
    )


# ==============================
# HUMAN ESCALATION
# ==============================

@app.post(
    "/tools/escalate-to-human",
    dependencies=[Depends(authenticate)]
)
def human_escalation(
    request: EscalationRequest
):

    return escalate_to_human(
        lead_id=request.lead_id,
        reason=request.reason
    )


# ==============================
# DO NOT CONTACT
# ==============================

@app.post(
    "/tools/mark-do-not-contact",
    dependencies=[Depends(authenticate)]
)
def opt_out(request: LeadRequest):

    return mark_do_not_contact(
        request.lead_id
    )


# ==============================
# SAVE CONVERSATION
# ==============================

@app.post(
    "/tools/save-conversation",
    dependencies=[Depends(authenticate)]
)
def conversation_save(
    request: ConversationRequest
):

    return save_conversation(
        lead_id=request.lead_id,
        summary=request.summary,
        language=request.language,
        outcome=request.outcome
    )


# ==============================
# DASHBOARD STATISTICS
# ==============================

@app.get(
    "/dashboard/stats",
    dependencies=[Depends(authenticate)]
)
def dashboard_stats():

    return get_dashboard_stats()
