"""Contact API router — POST /api/contact"""
from __future__ import annotations
import json
import os
import uuid
from typing import List
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from app.database import get_db
from app.models import ContactSubmission, ContactResponse
from app.config import UPLOAD_DIR
from app.services.notifications import notify_all

router = APIRouter(prefix="/api", tags=["contact"])


@router.post("/contact", response_model=ContactResponse)
async def submit_contact(
    name: str = Form(...),
    email: str = Form(...),
    org_name: str = Form(""),
    phone: str = Form(""),
    type: str = Form("general"),
    source: str = Form("web"),
    urgency: str = Form("normal"),
    message: str = Form(""),
    attachments: List[UploadFile] = File(default=[]),
):
    """
    接收联络表单提交，存入数据库并触发通知。
    Supports multipart/form-data with file attachments.
    """
    # Validate urgency
    if urgency not in ("low", "normal", "high", "urgent"):
        urgency = "normal"
    if type not in ("general", "business", "complaint", "praise", "inquiry", "partnership", "other"):
        type = "general"
    if source not in ("web", "phone", "email", "wechat", "referral", "other"):
        source = "web"

    # Handle file uploads
    attachment_paths = []
    if attachments:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        for f in attachments:
            if f.filename:
                # Sanitize filename
                safe_name = f"{uuid.uuid4().hex}_{f.filename.replace('..', '_').replace('/', '_')}"
                dest = UPLOAD_DIR / safe_name
                content = await f.read()
                with open(dest, "wb") as out:
                    out.write(content)
                attachment_paths.append(safe_name)

    # Insert into database
    db = await get_db()
    cursor = await db.execute(
        """
        INSERT INTO contacts (name, email, org_name, phone, type, source, urgency, message, attachments)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            name,
            email,
            org_name,
            phone,
            type,
            source,
            urgency,
            message,
            json.dumps(attachment_paths),
        ),
    )
    contact_id = cursor.lastrowid
    await db.commit()

    # Fetch the created record for notifications
    row = await db.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,))
    columns = [d[0] for d in row.description]
    row_data = dict(zip(columns, await row.fetchone()))

    contact_data = {
        **row_data,
        "attachments": attachment_paths,
    }

    # Fire notifications in background (don't block response)
    import asyncio
    asyncio.create_task(notify_all(contact_data))

    return ContactResponse(
        success=True,
        message="联络已提交，我们会尽快回复！",
        contact_id=contact_id,
    )
