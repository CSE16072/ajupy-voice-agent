
import os
import re
import secrets

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from twilio.rest import Client

from config import (
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER,
)


router = APIRouter()

PUBLIC_BASE_URL = os.getenv(
    "PUBLIC_BASE_URL",
    "https://ajupy-voice-agent.onrender.com"
).rstrip("/")

OUTBOUND_CALL_API_KEY = os.getenv("OUTBOUND_CALL_API_KEY")


class OutboundCallRequest(BaseModel):
    phone_number: str = Field(
        min_length=8,
        max_length=16
    )
    consent_confirmed: bool = False


@router.post("/twilio/outbound-call")
async def make_outbound_call(
    payload: OutboundCallRequest,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    # Require a configured API security key.
    if not OUTBOUND_CALL_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Outgoing calls are not configured yet."
        )

    if not x_api_key or not secrets.compare_digest(
        x_api_key,
        OUTBOUND_CALL_API_KEY
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid API key."
        )

    # Require customer consent.
    if payload.consent_confirmed is not True:
        raise HTTPException(
            status_code=400,
            detail="Customer consent is required."
        )

    # Validate international phone number format.
    phone_number = payload.phone_number.strip()

    if not re.fullmatch(r"\+[1-9]\d{7,14}", phone_number):
        raise HTTPException(
            status_code=400,
            detail="Use an international phone number, such as +91XXXXXXXXXX."
        )

    # Check Twilio account configuration.
    if not all([
        TWILIO_ACCOUNT_SID,
        TWILIO_AUTH_TOKEN,
        TWILIO_PHONE_NUMBER,
    ]):
        raise HTTPException(
            status_code=503,
            detail="Twilio account credentials are not configured."
        )

    try:
        twilio_client = Client(
            TWILIO_ACCOUNT_SID,
            TWILIO_AUTH_TOKEN
        )

        call = twilio_client.calls.create(
            to=phone_number,
            from_=TWILIO_PHONE_NUMBER,
            url=f"{PUBLIC_BASE_URL}/twilio/voice",
            method="POST",
        )

        return {
            "success": True,
            "message": "Outgoing call initiated.",
            "call_sid": call.sid,
            "status": call.status,
        }

    except Exception:
        # Do not expose account credentials or internal errors.
        raise HTTPException(
            status_code=502,
            detail="Unable to initiate the call. Check Twilio configuration."
        )
