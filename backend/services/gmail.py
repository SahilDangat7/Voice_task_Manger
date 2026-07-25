import base64
import email as email_lib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from services.google_auth import get_credentials
from googleapiclient.discovery import build


def _service():
    creds = get_credentials()
    if not creds:
        return None
    return build("gmail", "v1", credentials=creds)


def _not_connected():
    return {"error": "Gmail not connected. Say 'connect Google' to link your account."}


async def get_unread(max_results: int = 5, query: str = None) -> dict:
    svc = _service()
    if not svc:
        return _not_connected()
    try:
        q = "is:unread"
        if query:
            q += f" {query}"
        results = svc.users().messages().list(
            userId="me", q=q, maxResults=max_results
        ).execute()
        messages = results.get("messages", [])
        if not messages:
            return {"emails": [], "spoken": "You have no unread emails."}
        emails = []
        for m in messages:
            msg = svc.users().messages().get(
                userId="me", id=m["id"], format="metadata",
                metadataHeaders=["From", "Subject", "Date"]
            ).execute()
            headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
            snippet = msg.get("snippet", "")[:120]
            emails.append({
                "id": m["id"],
                "from": headers.get("From", ""),
                "subject": headers.get("Subject", "No subject"),
                "date": headers.get("Date", ""),
                "snippet": snippet,
            })
        spoken = f"You have {len(emails)} unread email{'s' if len(emails) > 1 else ''}. "
        spoken += f"Latest from {emails[0]['from'].split('<')[0].strip()}: {emails[0]['subject']}."
        return {"emails": emails, "count": len(emails), "spoken": spoken}
    except Exception as e:
        return {"error": str(e)}


async def search_emails(query: str, max_results: int = 5) -> dict:
    svc = _service()
    if not svc:
        return _not_connected()
    try:
        results = svc.users().messages().list(
            userId="me", q=query, maxResults=max_results
        ).execute()
        messages = results.get("messages", [])
        if not messages:
            return {"emails": [], "spoken": f"No emails found for '{query}'."}
        emails = []
        for m in messages:
            msg = svc.users().messages().get(
                userId="me", id=m["id"], format="metadata",
                metadataHeaders=["From", "Subject", "Date"]
            ).execute()
            headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
            emails.append({
                "id": m["id"],
                "from": headers.get("From", ""),
                "subject": headers.get("Subject", "No subject"),
                "date": headers.get("Date", ""),
                "snippet": msg.get("snippet", "")[:120],
            })
        spoken = f"Found {len(emails)} email{'s' if len(emails) > 1 else ''} matching '{query}'. "
        spoken += f"Most recent: {emails[0]['subject']} from {emails[0]['from'].split('<')[0].strip()}."
        return {"emails": emails, "count": len(emails), "spoken": spoken}
    except Exception as e:
        return {"error": str(e)}


async def draft_email(to: str, subject: str, body: str) -> dict:
    svc = _service()
    if not svc:
        return _not_connected()
    if not to or '@' not in to:
        return {
            "draft_id": None,
            "to": to,
            "subject": subject,
            "body": body,
            "spoken": f"I couldn't create the draft because '{to}' doesn't look like a valid email address. Please say the full email address including the at symbol."
        }
    try:
        msg = MIMEMultipart()
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        draft = svc.users().drafts().create(
            userId="me", body={"message": {"raw": raw}}
        ).execute()
        return {
            "draft_id": draft["id"],
            "to": to,
            "subject": subject,
            "body": body,
            "spoken": f"Draft created to {to} with subject '{subject}'. Open Gmail to review and send."
        }
    except Exception as e:
        return {"error": str(e)}


async def send_email(to: str, subject: str, body: str) -> dict:
    svc = _service()
    if not svc:
        return _not_connected()
    try:
        msg = MIMEMultipart()
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        sent = svc.users().messages().send(
            userId="me", body={"raw": raw}
        ).execute()
        return {
            "message_id": sent["id"],
            "to": to,
            "subject": subject,
            "spoken": f"Email sent to {to}."
        }
    except Exception as e:
        return {"error": str(e)}