"""Notification service: Zoho SMTP email + Telegram push"""
import smtplib
import ssl
import json
import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import (
    ZOHO_SMTP_HOST, ZOHO_SMTP_PORT, ZOHO_SMTP_USER, ZOHO_SMTP_PASS, ADMIN_EMAIL,
    TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
)


def _send_smtp_email(to_email: str, subject: str, html_body: str) -> bool:
    """Send a single email via Zoho SMTP (sync, call via asyncio.to_thread)."""
    msg = MIMEMultipart("alternative")
    msg["From"] = ZOHO_SMTP_USER
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(html_body, "html"))

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(ZOHO_SMTP_HOST, ZOHO_SMTP_PORT) as server:
            server.starttls(context=context)
            server.login(ZOHO_SMTP_USER, ZOHO_SMTP_PASS)
            server.sendmail(ZOHO_SMTP_USER, to_email, msg.as_string())
        print(f"[Email] Sent to {to_email}")
        return True
    except Exception as e:
        print(f"[Email] Failed to send to {to_email}: {e}")
        return False


async def send_email_notification(contact_data: dict) -> bool:
    """Send admin notification + auto-reply to submitter via Zoho SMTP."""
    if not ZOHO_SMTP_PASS:
        print("[Email] Skipped: no SMTP password configured")
        return False

    urgency_emoji = {"low": "🟢", "normal": "🔵", "high": "🟠", "urgent": "🔴"}.get(
        contact_data.get("urgency", "normal"), "🔵"
    )

    # 1. Admin Notification
    admin_html = f"""
    <h2>{urgency_emoji} 晋宜斋 — 新联络通知</h2>
    <table style="border-collapse:collapse;">
    <tr><td style="padding:4px 8px;"><strong>姓名</strong></td><td>{contact_data.get("name", "")}</td></tr>
    <tr><td style="padding:4px 8px;"><strong>邮箱</strong></td><td>{contact_data.get("email", "")}</td></tr>
    <tr><td style="padding:4px 8px;"><strong>组织</strong></td><td>{contact_data.get("org_name", "-")}</td></tr>
    <tr><td style="padding:4px 8px;"><strong>电话</strong></td><td>{contact_data.get("phone", "-")}</td></tr>
    <tr><td style="padding:4px 8px;"><strong>类型</strong></td><td>{contact_data.get("type", "")}</td></tr>
    <tr><td style="padding:4px 8px;"><strong>紧急度</strong></td><td>{contact_data.get("urgency", "")}</td></tr>
    </table>
    <h3>内容</h3>
    <p>{contact_data.get("message", "(无)")}</p>
    <hr>
    <p><small>Record #{contact_data.get("id", "?")} | {contact_data.get("created_at", "")}</small></p>
    """
    
    admin_task = asyncio.to_thread(
        _send_smtp_email,
        ADMIN_EMAIL,
        f"🐮 新联络 #{contact_data.get('id', '?')} — {contact_data.get('name', '')}",
        admin_html
    )

    # 2. Auto-reply to Submitter
    submitter_email = contact_data.get("email", "")
    submitter_task = None
    if submitter_email and "@" in submitter_email:
        reply_html = f"""
        <h2>感谢您的联络</h2>
        <p><strong>{contact_data.get("name", "")}</strong>，您好：</p>
        <p>我们已收到您的留言。晋宜斋团队会尽快查阅并回复您。</p>
        <hr>
        <p><small>留言内容：{contact_data.get("message", "(无)")[:200]}</small></p>
        <p><small>—— 晋宜斋 · Jin Yi Zhai 自动回复</small></p>
        """
        submitter_task = asyncio.to_thread(
            _send_smtp_email,
            submitter_email,
            "晋宜斋已收到您的联络 / Jin Yi Zhai Acknowledgement",
            reply_html
        )

    # Run both in parallel
    tasks = [admin_task]
    if submitter_task:
        tasks.append(submitter_task)
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return all(not isinstance(r, Exception) and r for r in results)


async def send_telegram_notification(contact_data: dict) -> bool:
    """Push notification to Telegram chat."""
    import httpx
    if not TELEGRAM_BOT_TOKEN:
        print("[Telegram] Skipped: no bot token configured")
        return False

    urgency_emoji = {"low": "🟢", "normal": "🔵", "high": "🟠", "urgent": "🔴"}.get(
        contact_data.get("urgency", "normal"), "🔵"
    )

    text = (
        f"🐮 *晋宜斋 — 新联络通知*\n\n"
        f"{urgency_emoji} *{contact_data.get('name', '')}*\n"
        f"📧 {contact_data.get('email', '')}\n"
        f"🏢 {contact_data.get('org_name', '-')}\n"
        f"📞 {contact_data.get('phone', '-')}\n"
        f"📋 类型: {contact_data.get('type', '')}\n"
        f"📡 来源: {contact_data.get('source', '')}\n"
        f"⚡ 紧急: {contact_data.get('urgency', '')}\n\n"
        f"💬 *内容:*\n{contact_data.get('message', '(无)')[:500]}\n\n"
        f"📝 Record #{contact_data.get('id', '?')} | {contact_data.get('created_at', '')}"
    )

    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": text,
                "parse_mode": "Markdown",
            })
            if resp.status_code == 200:
                print(f"[Telegram] Sent successfully to chat {TELEGRAM_CHAT_ID}")
                return True
            else:
                print(f"[Telegram] Failed: {resp.status_code} {resp.text}")
                return False
    except Exception as e:
        print(f"[Telegram] Error: {e}")
        return False


async def notify_all(contact_data: dict):
    """Fire all notification channels in parallel."""
    results = await asyncio.gather(
        send_email_notification(contact_data),
        send_telegram_notification(contact_data),
        return_exceptions=False,
    )
    return {"email": results[0], "telegram": results[1]}
