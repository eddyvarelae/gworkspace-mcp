import os
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar",
]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS_PATH = Path(os.getenv("GMAIL_MCP_CREDENTIALS", PROJECT_ROOT / "credentials.json"))
TOKEN_PATH = Path(os.getenv("GMAIL_MCP_TOKEN", PROJECT_ROOT / "token.json"))


def load_credentials(interactive: bool = False) -> Credentials:
    creds: Credentials | None = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            TOKEN_PATH.write_text(creds.to_json())
            return creds
        except Exception:
            creds = None

    if not interactive:
        raise RuntimeError(
            f"No valid Gmail credentials. Run `python -m gmail_mcp.auth` to authorize. "
            f"Looking for token at {TOKEN_PATH}."
        )

    if not CREDENTIALS_PATH.exists():
        raise FileNotFoundError(f"OAuth client secrets not found at {CREDENTIALS_PATH}")

    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_PATH.write_text(creds.to_json())
    return creds


def get_service():
    return build("gmail", "v1", credentials=load_credentials(), cache_discovery=False)


def get_calendar_service():
    return build("calendar", "v3", credentials=load_credentials(), cache_discovery=False)


def main() -> int:
    creds = load_credentials(interactive=True)
    service = build("gmail", "v1", credentials=creds, cache_discovery=False)
    profile = service.users().getProfile(userId="me").execute()
    print(f"Authorized as {profile['emailAddress']}")
    print(f"Token cached at {TOKEN_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
