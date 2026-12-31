"""Connects to Google Calendar. Run this file on its own to test the connection:

    python google_calendar.py
"""
import os
from datetime import datetime, timezone

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# The one permission we ask for: view and edit events. Nothing else in the account.
# If you change this, delete token.json and sign in again.
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def get_service():
    creds = None

    # 1. Have we signed in before?
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    # 2. Sign-ins expire after a while, so try to renew this one quietly.
    if creds and not creds.valid and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None  # can't be renewed, so sign in again below

    # 3. No usable sign-in: open the browser and ask.
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = flow.run_local_server(port=0)

    # 4. Remember it for next time.
    with open("token.json", "w") as file:
        file.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


if __name__ == "__main__":
    service = get_service()
    events = service.events().list(
        calendarId="primary",
        timeMin=datetime.now(timezone.utc).isoformat(),
        maxResults=5,
        singleEvents=True,
        orderBy="startTime",
    ).execute().get("items", [])

    print("Connected! Your next events:")
    for event in events:
        start = event["start"].get("dateTime", event["start"].get("date"))
        print(" -", start, event.get("summary", "(no title)"))
    if not events:
        print(" (none coming up)")
