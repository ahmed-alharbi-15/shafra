import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ContactRequest, User
from ..security import require

require_admin = require("viewAccounts")  # Owner و أدمن

router = APIRouter(prefix="/api/contact", tags=["Contact"])

_hits: dict[str, deque] = defaultdict(deque)
MAX_PER_HOUR = 5


class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: str = Field(default="site", max_length=20)
    message: str = Field(min_length=1, max_length=4000)
    contact: str = Field(default="", max_length=200)
    website: str = ""  # حقل مخفي للبوتات: لو انملأ نتجاهل الطلب


class ContactOut(BaseModel):
    id: int
    name: str
    kind: str
    message: str
    contact: str
    is_read: bool
    created_at: str


def _out(r: ContactRequest) -> ContactOut:
    return ContactOut(id=r.id, name=r.name, kind=r.kind, message=r.message, contact=r.contact,
                      is_read=r.is_read, created_at=r.created_at.isoformat())


@router.post("", status_code=201)
def send_request(data: ContactIn, request: Request, db: Session = Depends(get_db)):
    """طلب من صفحة تواصل — بدون تسجيل دخول"""
    if data.website:
        return {"ok": True}
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0].strip()
    now = time.time()
    q = _hits[ip]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= MAX_PER_HOUR:
        raise HTTPException(status_code=429, detail="أرسلت طلبات كثيرة، جرّب بعد شوي.")
    q.append(now)
    db.add(ContactRequest(name=data.name.strip(), kind=data.kind.strip() or "site",
                          message=data.message.strip(), contact=data.contact.strip()))
    db.commit()
    return {"ok": True}


@router.get("/admin/all", response_model=list[ContactOut])
def list_requests(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(ContactRequest).order_by(ContactRequest.created_at.desc())).all()
    return [_out(r) for r in rows]


@router.patch("/{req_id}/read", response_model=ContactOut)
def mark_read(req_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    r = db.get(ContactRequest, req_id)
    if not r:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    r.is_read = True
    db.commit()
    return _out(r)


@router.delete("/{req_id}", status_code=204)
def delete_request(req_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    r = db.get(ContactRequest, req_id)
    if not r:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    db.delete(r)
    db.commit()
