from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Category = Literal["site", "app", "dash"]
AssignableRole = Literal["admin", "moderator", "employee", "client"]
Priority = Literal["عالية", "متوسطة", "منخفضة"]
Status = Literal["متاح", "مشغول", "إجازة"]

PHONE_PATTERN = r"^\+?[0-9\s-]{8,16}$"


def _clean_phone(v: str | None) -> str:
    return (v or "").strip()


# ---------- Auth ----------
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str | None = None
    password: str = Field(min_length=8, max_length=72)
    remember: bool = False
    invite: str | None = Field(default=None, max_length=64)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("اكتب اسمك.")
        return v

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v):
        import re

        v = _clean_phone(v)
        if v and not re.match(PHONE_PATTERN, v):
            raise ValueError("رقم الجوال مو صحيح.")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str
    remember: bool = False


class MeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    phone: str | None = None
    domains: list[str] | None = None
    languages: list[str] | None = None
    status: Status | None = None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v):
        import re

        if v is None:
            return v
        v = _clean_phone(v)
        if v and not re.match(PHONE_PATTERN, v):
            raise ValueError("رقم الجوال مو صحيح.")
        return v


class EmailChange(BaseModel):
    newEmail: EmailStr
    password: str


class PasswordChange(BaseModel):
    oldPassword: str
    newPassword: str = Field(min_length=8, max_length=72)


class DeleteMe(BaseModel):
    password: str


class RoleIn(BaseModel):
    role: AssignableRole


class ActiveIn(BaseModel):
    active: bool


class NoteIn(BaseModel):
    note: str = Field(default="", max_length=2000)


class InviteIn(BaseModel):
    email: EmailStr
    role: Literal["admin", "moderator", "employee"] = "employee"


class InviteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: str
    token: str
    created_at: datetime
    used_at: datetime | None = None


class MeetingsIn(BaseModel):
    attended: int = Field(ge=0)
    total: int = Field(ge=0)


# ---------- Users out ----------
class HistoryRow(BaseModel):
    title: str
    project: str
    due: date | None
    done: date


class Meetings(BaseModel):
    attended: int
    total: int


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str | None  # None = مخفي عنك
    role: str
    domains: list[str]
    languages: list[str]
    status: str
    meetings: Meetings
    created_at: datetime
    last_login_at: datetime | None = None  # للـ Owner بس
    is_active: bool = True
    note: str | None = None  # ملاحظة داخلية: Owner والأدمن بس


class PersonOut(UserOut):
    history: list[HistoryRow]  # سجل التسليمات


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Tasks ----------
class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    text: str
    done: bool


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    project: str = Field(default="عام", max_length=150)
    due: date | None = None
    priority: Priority = "متوسطة"
    assignee: int | None = None
    assignee2: int | None = None
    items: list[str | ItemOut] = []
    link: str | None = Field(default=None, max_length=500)
    folder_id: int | None = None


class TaskPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    project: str | None = None
    due: date | None = None
    priority: Priority | None = None
    assignee: int | None = None
    assignee2: int | None = None
    link: str | None = Field(default=None, max_length=500)
    folder_id: int | None = None


class ItemIn(BaseModel):
    text: str = Field(min_length=1, max_length=300)


class ItemPatch(BaseModel):
    done: bool | None = None
    text: str | None = Field(default=None, min_length=1, max_length=300)


class TaskOut(BaseModel):
    id: int
    title: str
    project: str
    due: date | None
    priority: str
    assignee: int | None
    assignee2: int | None = None
    items: list[ItemOut]
    completed_at: date | None
    created_at: datetime
    link: str | None = None
    folder_id: int | None = None


class FolderIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class FolderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_by: str = ""
    created_at: datetime


# ---------- Income ----------
class IncomeIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    cat: Category
    amount: float = Field(gt=0)
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", examples=["2026-11"])
    client: str = Field(default="", max_length=200)
    paid: bool = True


class IncomeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    cat: Category | None = None
    amount: float | None = Field(default=None, gt=0)
    month: str | None = Field(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    client: str | None = Field(default=None, max_length=200)
    paid: bool | None = None


class IncomeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    cat: str
    amount: float
    month: str
    client: str = ""
    paid: bool = True
    created_at: datetime


# ---------- Claude Duet ----------
class DuetIncoming(BaseModel):
    sender: str = Field(default="", max_length=200)
    subject: str = Field(default="", max_length=250)
    body: str = Field(default="", max_length=12000)


class DuetGenerate(BaseModel):
    kind: Literal["report", "email", "task"]
    prompt: str = Field(default="", max_length=4000)
    sources: list[Literal["portal", "emails", "notes"]] = ["portal", "notes"]
    incoming: DuetIncoming | None = None  # إيميل وارد يلصقه الأونر (لين ينربط صندوق الوارد)
    to: str = Field(default="", max_length=200)


class DuetPatch(BaseModel):
    title: str | None = Field(default=None, max_length=250)
    body: str | None = Field(default=None, max_length=20000)
    meta: dict | None = None


class DuetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    status: str
    title: str = ""
    body: str = ""
    meta: dict = {}
    prompt: str = ""
    created_by: str = ""
    decided_by: str = ""
    created_at: datetime
    decided_at: datetime | None = None


# ---------- Obligations ----------
Period = Literal["monthly", "yearly", "once"]


class ObligationIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    amount: float = Field(gt=0)
    period: Period = "monthly"
    currency: Literal["USD", "SAR"] = "USD"
    renew_date: date | None = None
    note: str = Field(default="", max_length=300)


class ObligationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    amount: float | None = Field(default=None, gt=0)
    period: Period | None = None
    currency: Literal["USD", "SAR"] | None = None
    renew_date: date | None = None
    note: str | None = Field(default=None, max_length=300)


class ObligationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    amount: float
    period: str
    currency: str = "SAR"
    renew_date: date | None = None
    note: str = ""
    created_at: datetime


# ---------- Works ----------
class WorkBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    desc: str = ""
    cats: list[Category] = Field(min_length=1)
    tags: list[str] = []
    stack: str = ""
    kind: str = "site"
    href: str | None = None
    live_url: str | None = None
    image_url: str | None = None
    is_personal: bool = False
    is_published: bool = True
    sort_order: int = 0


class WorkCreate(WorkBase):
    slug: str = Field(min_length=1, max_length=120, pattern=r"^[a-z0-9-]+$")


class WorkUpdate(BaseModel):
    slug: str | None = Field(default=None, min_length=1, max_length=120, pattern=r"^[a-z0-9-]+$")
    title: str | None = None
    desc: str | None = None
    cats: list[Category] | None = None
    tags: list[str] | None = None
    stack: str | None = None
    kind: str | None = None
    href: str | None = None
    live_url: str | None = None
    image_url: str | None = None
    is_personal: bool | None = None
    is_published: bool | None = None
    sort_order: int | None = None


class WorkOut(WorkBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    created_at: datetime


class WorksListOut(BaseModel):
    items: list[WorkOut]
    counts: dict[str, int]


# ---------- Comments / Activity ----------
class CommentIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    user_name: str
    text: str
    created_at: datetime


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_name: str
    action: str
    detail: str
    created_at: datetime


# ---------- Chat / Announcements ----------
class PushKeys(BaseModel):
    p256dh: str = Field(min_length=10, max_length=200)
    auth: str = Field(min_length=4, max_length=100)


class PushSubIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2000)
    keys: PushKeys


class PushEndpointIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2000)


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class ChatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    channel: str
    user_id: int | None
    user_name: str
    role: str
    text: str
    created_at: datetime


class ChatSummaryRow(BaseModel):
    channel: str
    last_id: int
    last_user_id: int | None
    last_user_name: str = ""  # للتنبيه: مين أرسل
    last_text: str = ""  # أول جزء من آخر رسالة


class AnnouncementIn(BaseModel):
    text: str = Field(min_length=1, max_length=400)


class AnnouncementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_name: str
    text: str
    created_at: datetime
