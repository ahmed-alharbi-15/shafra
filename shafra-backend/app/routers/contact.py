import time
from collections import defaultdict, deque

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings, send_mail
from ..database import get_db
from ..models import ContactRequest, Task, TaskItem, User
from ..security import require
from ..serializers import log_activity

require_admin = require("viewAccounts")  # Owner و أدمن (الحذف)
require_team = require("viewRequests")  # كل الفريق (عرض وحالة وملاحظات)
require_maker = require("createTask")  # تحويل لمهمة: مشرف وأعلى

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
    status: str = "new"
    notes: str = ""
    task_id: int | None = None
    created_at: str


STATUSES = {"new", "contacted", "negotiating", "accepted", "rejected", "task"}
STATUS_AR = {"new": "جديد", "contacted": "تم التواصل", "negotiating": "قيد التفاوض", "accepted": "تم الاتفاق", "rejected": "مرفوض", "task": "تحوّل لمهمة"}


class ContactPatch(BaseModel):
    status: str | None = None
    notes: str | None = Field(default=None, max_length=4000)


def _out(r: ContactRequest) -> ContactOut:
    return ContactOut(id=r.id, name=r.name, kind=r.kind, message=r.message, contact=r.contact,
                      is_read=r.is_read, status=r.status or "new", notes=r.notes or "", task_id=r.task_id,
                      created_at=r.created_at.isoformat())


@router.post("", status_code=201)
def send_request(data: ContactIn, request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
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
    notify = get_settings().NOTIFY_EMAIL.strip()
    if notify:
        background.add_task(
            send_mail, notify, f"طلب جديد من {data.name.strip()} — شفرة",
            f"الاسم: {data.name.strip()}\nالنوع: {data.kind}\nالتواصل: {data.contact.strip() or '—'}\n\n{data.message.strip()}",
        )
    return {"ok": True}


@router.get("/admin/all", response_model=list[ContactOut])
def list_requests(_: User = Depends(require_team), db: Session = Depends(get_db)):
    # العملاء اللي لقاهم الوكلاء ما يطلعون هنا أبد: قبل الموافقة في قسم الوكلاء، وبعدها في Claude Duet
    rows = db.scalars(select(ContactRequest).where(ContactRequest.status.not_in(("suggested", "duet"))).order_by(ContactRequest.created_at.desc())).all()
    return [_out(r) for r in rows]


@router.patch("/{req_id}/read", response_model=ContactOut)
def mark_read(req_id: int, _: User = Depends(require_team), db: Session = Depends(get_db)):
    r = db.get(ContactRequest, req_id)
    if not r:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    r.is_read = True
    db.commit()
    return _out(r)


@router.delete("/{req_id}", status_code=204)
def delete_request(req_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    r = db.get(ContactRequest, req_id)
    if not r:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    log_activity(db, user, "حذف طلب", r.name)
    db.delete(r)
    db.commit()


@router.patch("/{req_id}", response_model=ContactOut)
def update_request(req_id: int, data: ContactPatch, user: User = Depends(require_team), db: Session = Depends(get_db)):
    """حالة الطلب والملاحظات الداخلية"""
    r = db.get(ContactRequest, req_id)
    if not r:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    if data.status is not None:
        if data.status not in STATUSES:
            raise HTTPException(status_code=400, detail="حالة غير معروفة")
        if data.status != r.status:
            log_activity(db, user, "حالة طلب", f"{r.name}: {STATUS_AR[data.status]}")
        r.status = data.status
        r.is_read = True
    if data.notes is not None:
        r.notes = data.notes.strip()
    db.commit()
    return _out(r)


@router.post("/{req_id}/to-task", response_model=ContactOut)
def to_task(req_id: int, user: User = Depends(require_maker), db: Session = Depends(get_db)):
    """يحوّل الطلب لمهمة جاهزة في بوابة الفريق"""
    r = db.get(ContactRequest, req_id)
    if not r:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    if r.task_id:
        raise HTTPException(status_code=400, detail="الطلب متحوّل لمهمة من قبل.")
    task = Task(title=f"طلب: {r.name}"[:200], project=f"فكرة: {r.name}"[:150], priority="متوسطة")
    task.items.append(TaskItem(text="التواصل مع العميل وفهم المطلوب", done=False))
    task.items.append(TaskItem(text=r.message.strip().replace("\n", " ")[:300], done=False))
    db.add(task)
    db.flush()
    r.task_id = task.id
    r.status = "task"
    r.is_read = True
    log_activity(db, user, "طلب → مهمة", r.name)
    db.commit()
    return _out(r)
