"""Pydantic models for 晋宜斋联络系统 API"""
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime


class ContactSubmission(BaseModel):
    """Incoming contact form submission."""
    name: str = Field(..., min_length=1, max_length=100, description="联系人姓名")
    email: str = Field(..., description="电子邮箱")
    org_name: str = Field("", max_length=200, description="组织/公司名称")
    phone: str = Field("", max_length=30, description="联系电话")
    type: str = Field("general", description="联络类型")
    source: str = Field("web", description="来源渠道")
    urgency: str = Field("normal", description="紧急程度: low/normal/high/urgent")
    message: str = Field("", max_length=5000, description="联络内容")
    # attachments: list of filenames (handled via multipart form)
    attachments: List[str] = Field(default_factory=list, description="附件文件名列表")


class ContactResponse(BaseModel):
    """Response after submitting a contact."""
    success: bool
    message: str
    contact_id: Optional[int] = None


class ContactRecord(BaseModel):
    """Full contact record from database."""
    id: int
    name: str
    email: str
    org_name: str
    phone: str
    type: str
    source: str
    urgency: str
    message: str
    attachments: List[str] = []
    tags: List[str] = []
    status: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class UpdateContactRequest(BaseModel):
    """Request body for updating a contact."""
    status: Optional[str] = None
    tags: Optional[List[str]] = None
    message: Optional[str] = None


class AdminLogin(BaseModel):
    """Admin login credentials."""
    username: str
    password: str


class AdminLoginResponse(BaseModel):
    """Response after admin login."""
    success: bool
    token: Optional[str] = None
    message: str = ""


# Valid values for filtering
VALID_TYPES = ["general", "business", "complaint", "praise", "inquiry", "partnership", "other"]
VALID_STATUSES = ["new", "contacted", "in_progress", "resolved", "archived"]
VALID_URGENCY = ["low", "normal", "high", "urgent"]
VALID_SOURCES = ["web", "phone", "email", "wechat", "referral", "other"]
