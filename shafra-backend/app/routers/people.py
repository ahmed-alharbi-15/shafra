import json
import logging
import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..config import get_settings, send_mail
from ..database import SessionLocal
from ..models import STAFF, ActivityLog, Announcement, AppMeta, ChatMessage, Invite, PushSubscription, User
from ..schemas import ActiveIn, ActivityOut, AnnouncementIn, AnnouncementOut, ChatIn, ChatOut, ChatSummaryRow, InviteIn, PushEndpointIn, PushSubIn, InviteOut, MeetingsIn, NoteIn, PersonOut, RoleIn, UserOut
from ..security import can, require, require_staff
from ..serializers import log_activity, person_out, user_out

router = APIRouter(tags=["People & Roles"])
log = logging.getLogger("shafra.push")


@router.get("/api/people", response_model=list[PersonOut])
def people(viewer: User = Depends(require_staff), db: Session = Depends(get_db)):
    """الموظفين (كل رتبة غير عميل)، مع سجل تسليماتهم"""
    users = db.scalars(select(User).where(User.role.in_(STAFF)).order_by(User.id)).all()
    order = {r: i for i, r in enumerate(STAFF)}
    users = sorted(users, key=lambda u: (order.get(u.role, 9), u.id))
    return [person_out(db, u, viewer) for u in users]


@router.get("/api/activity", response_model=list[ActivityOut])
def activity(limit: int = 100, _: User = Depends(require("viewAccounts")), db: Session = Depends(get_db)):
    """آخر نشاط في البوابة (Owner والأدمن)"""
    return db.scalars(select(ActivityLog).order_by(ActivityLog.id.desc()).limit(max(1, min(limit, 300)))).all()


@router.get("/api/users", response_model=list[UserOut])
def all_users(viewer: User = Depends(require("manageRoles")), db: Session = Depends(get_db)):
    """كل الحسابات حتى العملاء — لإدارة الرتب (Owner بس)"""
    return [user_out(u, viewer) for u in db.scalars(select(User).order_by(User.id)).all()]


@router.patch("/api/users/{user_id}/role", response_model=UserOut)
def set_role(user_id: int, data: RoleIn, viewer: User = Depends(require("manageRoles")), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="الحساب غير موجود.")
    if user.role == "owner":
        raise HTTPException(status_code=400, detail="رتبة Owner ثابتة.")
    log_activity(db, viewer, "تغيير رتبة", f"{user.name}: {data.role}")
    user.role = data.role
    db.commit()
    db.refresh(user)
    return user_out(user, viewer)


@router.patch("/api/users/{user_id}/meetings", response_model=UserOut)
def set_meetings(user_id: int, data: MeetingsIn, viewer: User = Depends(require("manageRoles")), db: Session = Depends(get_db)):
    """حضور الاجتماعات (Owner بس)"""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="الحساب غير موجود.")
    if data.attended > data.total:
        raise HTTPException(status_code=400, detail="الحضور أكثر من عدد الاجتماعات.")
    user.meetings_attended, user.meetings_total = data.attended, data.total
    db.commit()
    db.refresh(user)
    return user_out(user, viewer)


@router.patch("/api/users/{user_id}/active", response_model=UserOut)
def set_active(user_id: int, data: ActiveIn, viewer: User = Depends(require("viewAccounts")), db: Session = Depends(get_db)):
    """إيقاف أو تفعيل حساب (Owner والأدمن). الـ Owner وحسابك ما ينوقف."""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="الحساب غير موجود.")
    if user.role == "owner" or user.id == viewer.id:
        raise HTTPException(status_code=400, detail="ما تقدر توقف هذا الحساب.")
    if user.role == "admin" and viewer.role != "owner":
        raise HTTPException(status_code=403, detail="إيقاف الأدمن للـ Owner بس.")
    user.is_active = data.active
    log_activity(db, viewer, "تفعيل حساب" if data.active else "إيقاف حساب", user.name)
    db.commit()
    db.refresh(user)
    return user_out(user, viewer)


@router.patch("/api/users/{user_id}/note", response_model=UserOut)
def set_note(user_id: int, data: NoteIn, viewer: User = Depends(require("viewAccounts")), db: Session = Depends(get_db)):
    """ملاحظة داخلية عن الموظف (Owner والأدمن بس)"""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="الحساب غير موجود.")
    user.staff_note = data.note.strip()
    db.commit()
    db.refresh(user)
    return user_out(user, viewer)


@router.get("/api/users/{user_id}/activity", response_model=list[ActivityOut])
def user_activity(user_id: int, _: User = Depends(require("viewAccounts")), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="الحساب غير موجود.")
    return db.scalars(select(ActivityLog).where(ActivityLog.user_name == user.name).order_by(ActivityLog.id.desc()).limit(15)).all()


# ---------- دعوات الموظفين ----------
@router.post("/api/invites", response_model=InviteOut, status_code=201)
def create_invite(data: InviteIn, background: BackgroundTasks, viewer: User = Depends(require("manageRoles")), db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status_code=400, detail="هذا الإيميل عنده حساب من قبل، غيّر رتبته من القائمة.")
    old = db.scalars(select(Invite).where(Invite.email == email, Invite.used_at.is_(None))).all()
    for o in old:
        db.delete(o)
    inv = Invite(email=email, role=data.role, token=secrets.token_urlsafe(24))
    db.add(inv)
    log_activity(db, viewer, "دعوة موظف", email)
    db.commit()
    db.refresh(inv)
    link = f"{get_settings().SITE_URL.rstrip('/')}/login.html?invite={inv.token}"
    background.add_task(send_mail, email, "دعوة للانضمام لفريق شفرة", f"انضم لفريق شفرة من الرابط:\n{link}\n\nالرابط خاص بإيميلك ويشتغل مرة وحدة.")
    return inv


@router.get("/api/invites", response_model=list[InviteOut])
def list_invites(_: User = Depends(require("manageRoles")), db: Session = Depends(get_db)):
    return db.scalars(select(Invite).where(Invite.used_at.is_(None)).order_by(Invite.id.desc())).all()


@router.delete("/api/invites/{invite_id}", status_code=204)
def delete_invite(invite_id: int, _: User = Depends(require("manageRoles")), db: Session = Depends(get_db)):
    inv = db.get(Invite, invite_id)
    if inv:
        db.delete(inv)
        db.commit()


@router.get("/api/invites/{token}/info")
def invite_info(token: str, db: Session = Depends(get_db)):
    """للصفحة العامة: يعرض إيميل الدعوة ورتبتها (بدون تسجيل دخول)"""
    inv = db.scalar(select(Invite).where(Invite.token == token))
    if not inv or inv.used_at is not None:
        raise HTTPException(status_code=404, detail="الدعوة غير صالحة أو مستخدمة.")
    return {"email": inv.email, "role": inv.role}


# ---------- شات الفريق ----------
def _channel_ok(channel: str, user: User, db: Session) -> bool:
    """مين يقدر يدخل القناة: عامة لكل الموظفين، الإدارة للـ Owner والأدمن، والخاصة لطرفيها فقط"""
    if channel == "general":
        return True
    if channel == "admins":
        return can("viewAccounts", user)
    if channel.startswith("dm:"):
        try:
            a, b = (int(x) for x in channel[3:].split("-"))
        except ValueError:
            return False
        if a >= b or user.id not in (a, b):
            return False
        other = db.get(User, b if user.id == a else a)
        return bool(other and other.role in STAFF)
    return False


@router.get("/api/chat/summary", response_model=list[ChatSummaryRow])
def chat_summary(viewer: User = Depends(require_staff), db: Session = Depends(get_db)):
    """آخر رسالة في كل قناة أقدر أشوفها — للتنبيه بغير المقروء"""
    conds = [ChatMessage.channel == "general", ChatMessage.channel.like(f"dm:{viewer.id}-%"), ChatMessage.channel.like(f"dm:%-{viewer.id}")]
    if can("viewAccounts", viewer):
        conds.append(ChatMessage.channel == "admins")
    rows = db.execute(select(ChatMessage.channel, func.max(ChatMessage.id)).where(or_(*conds)).group_by(ChatMessage.channel)).all()
    out = []
    for ch, last_id in rows:
        last = db.get(ChatMessage, last_id)
        out.append(ChatSummaryRow(channel=ch, last_id=last_id, last_user_id=last.user_id if last else None,
                                  last_user_name=(last.user_name if last else "") or "", last_text=((last.text if last else "") or "")[:140]))
    return out


@router.get("/api/chat/{channel}/messages", response_model=list[ChatOut])
def chat_messages(channel: str, after: int = 0, viewer: User = Depends(require_staff), db: Session = Depends(get_db)):
    if not _channel_ok(channel, viewer, db):
        raise HTTPException(status_code=403, detail="ما عندك صلاحية لهذي القناة.")
    q = select(ChatMessage).where(ChatMessage.channel == channel)
    if after > 0:
        return db.scalars(q.where(ChatMessage.id > after).order_by(ChatMessage.id).limit(100)).all()
    return list(reversed(db.scalars(q.order_by(ChatMessage.id.desc()).limit(60)).all()))


# ---------- إشعارات الجهاز (Web Push) ----------
def _vapid_keys(db: Session) -> tuple[str, str]:
    """مفاتيح VAPID: تنولد مرة وحدة أول تشغيل وتنحفظ في app_meta — ما تحتاج متغيرات بيئة"""
    from py_vapid import Vapid, b64urlencode
    from cryptography.hazmat.primitives import serialization

    priv, pub = db.get(AppMeta, "vapid_private"), db.get(AppMeta, "vapid_public")
    if priv and pub:
        return priv.value, pub.value
    v = Vapid()
    v.generate_keys()
    raw_priv = b64urlencode(v.private_key.private_numbers().private_value.to_bytes(32, "big"))
    raw_pub = b64urlencode(v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
    db.merge(AppMeta(key="vapid_private", value=raw_priv))
    db.merge(AppMeta(key="vapid_public", value=raw_pub))
    db.commit()
    return raw_priv, raw_pub


def _recipients(channel: str, sender_id: int, db: Session) -> list[int]:
    """مين يوصله إشعار رسالة في هذي القناة (غير المرسل)"""
    if channel.startswith("dm:"):
        try:
            ids = [int(x) for x in channel[3:].split("-")]
        except ValueError:
            return []
        return [i for i in ids if i != sender_id]
    users = db.scalars(select(User).where(User.role.in_(STAFF), User.is_active.is_(True), User.id != sender_id)).all()
    if channel == "admins":
        users = [u for u in users if can("viewAccounts", u)]
    return [u.id for u in users]


def send_push(user_ids: list[int], payload: dict) -> None:
    """يرسل الإشعار لكل أجهزة هالأشخاص. يشتغل بالخلفية بعد الرد، والجهاز اللي انتهى اشتراكه ينمسح"""
    if not user_ids:
        return
    try:
        from pywebpush import WebPushException, webpush
        from py_vapid import Vapid
    except ImportError:
        log.warning("pywebpush مو مثبت — ما انرسلت إشعارات")
        return
    with SessionLocal() as db:
        subs = db.scalars(select(PushSubscription).where(PushSubscription.user_id.in_(user_ids))).all()
        if not subs:
            return
        priv, _ = _vapid_keys(db)
        vapid = Vapid.from_raw(priv.encode())
        st = get_settings()
        subject = "mailto:" + (st.NOTIFY_EMAIL or st.SMTP_FROM or "team@shafra.app")
        body = json.dumps(payload, ensure_ascii=False)
        dead = []
        for s in subs:
            try:
                webpush({"endpoint": s.endpoint, "keys": {"p256dh": s.p256dh, "auth": s.auth}}, data=body,
                        vapid_private_key=vapid, vapid_claims={"sub": subject}, ttl=86400, timeout=10)
            except WebPushException as e:
                code = getattr(e.response, "status_code", None)
                if code in (404, 410):
                    dead.append(s)
                else:
                    log.warning("push فشل (%s): %s", code, e)
            except Exception as e:  # noqa: BLE001 — إشعار فاشل ما يوقف الشات
                log.warning("push فشل: %s", e)
        for s in dead:
            db.delete(s)
        db.commit()


@router.get("/api/push/key")
def push_key(_: User = Depends(require_staff), db: Session = Depends(get_db)):
    return {"key": _vapid_keys(db)[1]}


@router.post("/api/push/subscribe", status_code=204)
def push_subscribe(data: PushSubIn, viewer: User = Depends(require_staff), db: Session = Depends(get_db)):
    if not data.endpoint.startswith("https://"):
        raise HTTPException(status_code=400, detail="رابط الإشعارات غير صالح.")
    row = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == data.endpoint))
    if row is None:
        row = PushSubscription(endpoint=data.endpoint, user_id=viewer.id, p256dh=data.keys.p256dh, auth=data.keys.auth)
        db.add(row)
    else:  # نفس الجهاز دخل بحساب ثاني، أو تجددت المفاتيح
        row.user_id, row.p256dh, row.auth = viewer.id, data.keys.p256dh, data.keys.auth
    db.commit()


@router.post("/api/push/test", status_code=202)
def push_test(background: BackgroundTasks, viewer: User = Depends(require_staff), db: Session = Depends(get_db)):
    """إشعار تجربة لأجهزتي بعد 10 ثواني — عشان أقفل الموقع وأتأكد إنه يوصل"""
    n = db.scalar(select(func.count()).select_from(PushSubscription).where(PushSubscription.user_id == viewer.id)) or 0
    if not n:
        raise HTTPException(status_code=404, detail="ما فيه جهاز مفعّل فيه الإشعارات لحسابك.")

    def later():
        import time
        time.sleep(10)
        send_push([viewer.id], {"title": "شفرة · تجربة", "body": "الإشعارات شغالة على هذا الجهاز ✓", "tag": "push-test", "url": "team.html#chat"})
    background.add_task(later)
    return {"devices": n}


@router.post("/api/push/unsubscribe", status_code=204)
def push_unsubscribe(data: PushEndpointIn, viewer: User = Depends(require_staff), db: Session = Depends(get_db)):
    row = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == data.endpoint, PushSubscription.user_id == viewer.id))
    if row is not None:
        db.delete(row)
        db.commit()


@router.post("/api/chat/{channel}/messages", response_model=ChatOut, status_code=201)
def chat_send(channel: str, data: ChatIn, background: BackgroundTasks, viewer: User = Depends(require_staff), db: Session = Depends(get_db)):
    if not _channel_ok(channel, viewer, db):
        raise HTTPException(status_code=403, detail="ما عندك صلاحية لهذي القناة.")
    text = data.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="الرسالة فاضية.")
    msg = ChatMessage(channel=channel, user_id=viewer.id, user_name=viewer.name, role=viewer.role, text=text)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    where = "الشات العام" if channel == "general" else "شات الإدارة" if channel == "admins" else "رسالة خاصة"
    background.add_task(send_push, _recipients(channel, viewer.id, db), {
        "title": f"{where} · {viewer.name}", "body": text[:180], "tag": f"chat-{channel}",
        "url": "team.html?ch=" + channel + "#chat"})
    return msg


@router.delete("/api/chat/messages/{msg_id}", status_code=204)
def chat_delete(msg_id: int, viewer: User = Depends(require_staff), db: Session = Depends(get_db)):
    msg = db.get(ChatMessage, msg_id)
    if not msg:
        return
    if msg.user_id != viewer.id and not can("manageRoles", viewer):
        raise HTTPException(status_code=403, detail="تقدر تحذف رسائلك بس.")
    db.delete(msg)
    db.commit()


# ---------- تنبيه الـ Owner للجميع ----------
@router.post("/api/announcements", response_model=AnnouncementOut, status_code=201)
def announce(data: AnnouncementIn, background: BackgroundTasks, viewer: User = Depends(require("manageRoles")), db: Session = Depends(get_db)):
    ann = Announcement(user_name=viewer.name, text=data.text.strip())
    db.add(ann)
    log_activity(db, viewer, "تنبيه للفريق", ann.text[:80])
    db.commit()
    db.refresh(ann)
    background.add_task(send_push, _recipients("general", viewer.id, db), {
        "title": f"تنبيه من {viewer.name}", "body": ann.text[:180], "tag": f"ann-{ann.id}", "url": "team.html"})
    return ann


@router.get("/api/announcements", response_model=list[AnnouncementOut])
def announcements(after: int = 0, _: User = Depends(require_staff), db: Session = Depends(get_db)):
    q = select(Announcement)
    if after > 0:
        return db.scalars(q.where(Announcement.id > after).order_by(Announcement.id).limit(20)).all()
    return list(reversed(db.scalars(q.order_by(Announcement.id.desc()).limit(1)).all()))
