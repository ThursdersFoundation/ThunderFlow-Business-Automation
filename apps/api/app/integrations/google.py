"""Google integration — OAuth 2.0 URL building, token exchange and Calendar quick-add."""

import httpx

from app.core.config import settings
from app.core.exceptions import IntegrationError

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
CALENDAR_API = "https://www.googleapis.com/calendar/v3"


def build_auth_url(redirect_uri: str, scope: str = "openid email profile") -> str:
    """Authorization-code flow entry point."""
    if not settings.GOOGLE_CLIENT_ID:
        raise IntegrationError("GOOGLE_CLIENT_ID is not configured")
    params = "&".join(
        [
            f"client_id={settings.GOOGLE_CLIENT_ID}",
            f"redirect_uri={redirect_uri}",
            "response_type=code",
            f"scope={scope.replace(' ', '%20')}",
            "access_type=offline",
            "prompt=consent",
        ]
    )
    return f"{AUTH_URL}?{params}"


def exchange_code(code: str, redirect_uri: str) -> dict:
    """Exchange an authorization code for an access/refresh token pair."""
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise IntegrationError("Google OAuth credentials are not configured")
    try:
        response = httpx.post(
            TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=10.0,
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        raise IntegrationError(f"Google token exchange failed: {exc}") from exc


def add_calendar_event(access_token: str, title: str, start_rfc3339: str, duration_minutes: int = 60) -> dict:
    """Insert a calendar event (used when projects get scheduled deadlines)."""
    from datetime import datetime, timedelta

    start = datetime.fromisoformat(start_rfc3339)
    end = start + timedelta(minutes=duration_minutes)
    body = {
        "summary": title,
        "start": {"dateTime": start.isoformat(), "timeZone": "UTC"},
        "end": {"dateTime": end.isoformat(), "timeZone": "UTC"},
    }
    try:
        response = httpx.post(
            f"{CALENDAR_API}/calendars/primary/events",
            headers={"Authorization": f"Bearer {access_token}"},
            json=body,
            timeout=10.0,
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        raise IntegrationError(f"Google Calendar insert failed: {exc}") from exc
