from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

SCHEMA_VERSION = "3"

ROLES = ("owner", "admin", "moderator", "employee", "client")
STAFF = ("owner", "admin", "moderator", "employee")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AppMeta(Base):
    __tablename__ = "app_meta"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[str] = mapped_column(String(200))


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(30), default="")
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="client", index=True)
    domains: Mapped[list] = mapped_column(JSON, default=list)  # مجالات العمل
    languages: Mapped[list] = mapped_column(JSON, default=list)  # لغات البرمجة
    status: Mapped[str] = mapped_column(String(20), default="متاح")  # متاح | مشغول | إجازة
    meetings_attended: Mapped[int] = mapped_column(Integer, default=0)
    meetings_total: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # false = حساب موقوف
    staff_note: Mapped[str] = mapped_column(Text, default="")  # ملاحظة داخلية (Owner والأدمن بس)

    tasks: Mapped[list["Task"]] = relationship(back_populates="assignee")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    project: Mapped[str] = mapped_column(String(150), default="عام")
    priority: Mapped[str] = mapped_column(String(20), default="متوسطة")  # عالية | متوسطة | منخفضة
    due: Mapped[date | None] = mapped_column(Date, nullable=True)
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # المسؤول الثاني (اختياري) — بدون علاقة ORM عشان ما تتعارض مع assignee
    assignee2_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # أول مرة شافها المسؤول
    seen_by: Mapped[str] = mapped_column(String(120), default="")
    link: Mapped[str | None] = mapped_column(String(500), nullable=True)  # رابط الموقع (اختياري)
    folder_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)  # ملف المهام (اختياري)
    completed_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    assignee: Mapped[User | None] = relationship(back_populates="tasks")
    items: Mapped[list["TaskItem"]] = relationship(
        back_populates="task", cascade="all, delete-orphan", order_by="TaskItem.id"
    )


class TaskFolder(Base):
    """ملف يجمع مهام (مثلاً: كل مهام عميل أو مشروع)"""

    __tablename__ = "task_folders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    created_by: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TaskItem(Base):
    __tablename__ = "task_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(String(300))
    done: Mapped[bool] = mapped_column(Boolean, default=False)

    task: Mapped[Task] = relationship(back_populates="items")


class DuetItem(Base):
    """مخرجات Claude Duet: تقرير | إيميل | مهمة مقترحة — الأونرز بس"""

    __tablename__ = "duet_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(10), index=True)  # report | email | task
    status: Mapped[str] = mapped_column(String(12), default="draft")  # report: ready | email: draft/sent/rejected | task: pending/approved/rejected
    title: Mapped[str] = mapped_column(String(250), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    meta: Mapped[dict] = mapped_column(JSON, default=dict)  # task: project/priority/due/assignee/items — email: to/subject/incoming
    prompt: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str] = mapped_column(String(120), default="")
    decided_by: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Obligation(Base):
    """التزام على الشركة (اشتراك/دومين/استضافة...) — للأونر بس"""

    __tablename__ = "obligations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    amount: Mapped[float] = mapped_column(Float)
    period: Mapped[str] = mapped_column(String(10), default="monthly")  # monthly | yearly | once
    currency: Mapped[str] = mapped_column(String(3), default="USD")  # USD | SAR
    renew_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # تاريخ التجديد/الاستحقاق
    note: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Income(Base):
    """دفعة دخل في صفحة الحسابات"""

    __tablename__ = "income"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    cat: Mapped[str] = mapped_column(String(20))  # site | app | dash
    amount: Mapped[float] = mapped_column(Float)
    month: Mapped[str] = mapped_column(String(7), index=True)  # 2026-11
    client: Mapped[str] = mapped_column(String(200), default="")
    paid: Mapped[bool] = mapped_column(Boolean, default=True)  # مدفوعة أو معلّقة
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Work(Base):
    """عمل معروض في صفحة الأعمال (اختياري — الموقع حاليًا يقرأ من projects-data.js)"""

    __tablename__ = "works"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    desc: Mapped[str] = mapped_column(Text, default="")
    cats: Mapped[list] = mapped_column(JSON, default=list)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    stack: Mapped[str] = mapped_column(String(300), default="")
    kind: Mapped[str] = mapped_column(String(30), default="site")
    href: Mapped[str | None] = mapped_column(String(500), nullable=True)
    live_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)  # رابط أو صورة مرفوعة (data URL)
    is_personal: Mapped[bool] = mapped_column(Boolean, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ContactRequest(Base):
    """طلب مشروع وصل من صفحة تواصل في الموقع"""

    __tablename__ = "contact_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(20), default="site")
    message: Mapped[str] = mapped_column(Text)
    contact: Mapped[str] = mapped_column(String(200), default="")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default="new")  # new | contacted | negotiating | accepted | rejected | task
    notes: Mapped[str] = mapped_column(Text, default="")
    task_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    agent: Mapped[str] = mapped_column(String(40), default="")  # الوكيل اللي لقى العميل (فاضي = من صفحة تواصل)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Agent(Base):
    """وكيل Claude يشتغل بجدول ويرفع تقارير للداشبورد — الأونرز بس يشوفونه"""

    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(60))
    job: Mapped[str] = mapped_column(String(300), default="")
    title: Mapped[str] = mapped_column(String(60), default="")  # لقبه: صيّاد العملاء
    quote: Mapped[str] = mapped_column(String(300), default="")  # جملته بأسلوبه
    traits: Mapped[list] = mapped_column(JSON, default=list)  # صفات شخصيته
    color: Mapped[str] = mapped_column(String(9), default="#B8F34A")
    schedule: Mapped[str] = mapped_column(String(120), default="")  # نص يطلع في الكرت
    run_hours: Mapped[list] = mapped_column(JSON, default=list)  # ساعات التشغيل بتوقيت الرياض
    paused: Mapped[bool] = mapped_column(Boolean, default=False)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_status: Mapped[str] = mapped_column(String(12), default="")  # ok | problem | error
    last_result: Mapped[str] = mapped_column(String(300), default="")
    last_report_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    runs: Mapped[int] = mapped_column(Integer, default=0)
    room_seen: Mapped[int] = mapped_column(Integer, default=0)  # آخر رسالة قراها في الغرفة
    room_done: Mapped[int] = mapped_column(Integer, default=0)  # آخر رسالة رد بعد ما قراها
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AgentMessage(Base):
    """غرفة الوكلاء: شات جماعي بين الوكلاء والأونرز"""

    __tablename__ = "agent_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(120), default="")
    text: Mapped[str] = mapped_column(Text)
    report_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mentions: Mapped[list] = mapped_column(JSON, default=list)  # slugs الوكلاء المذكورين
    fired: Mapped[list] = mapped_column(JSON, default=list)  # اللي اشتغلوا على طول بسبب النداء
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class AgentRun(Base):
    """سجل كل تشغيل للوكيل — منه تنحسب أرقام الأسبوع"""

    __tablename__ = "agent_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    agent_id: Mapped[int] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="ok")
    result: Mapped[str] = mapped_column(String(300), default="")
    report_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    leads: Mapped[int] = mapped_column(Integer, default=0)
    complaints: Mapped[int] = mapped_column(Integer, default=0)
    problems: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class TaskComment(Base):
    """تعليق على مهمة"""

    __tablename__ = "task_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    user_name: Mapped[str] = mapped_column(String(120), default="")
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ActivityLog(Base):
    """سجل نشاط البوابة: مين سوى إيش ومتى"""

    __tablename__ = "activity_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_name: Mapped[str] = mapped_column(String(120), default="")
    action: Mapped[str] = mapped_column(String(60))
    detail: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class Invite(Base):
    """دعوة موظف: الـ Owner يكتب الإيميل والرتبة ويوصله رابط ينشئ منه حسابه"""

    __tablename__ = "invites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), index=True)
    role: Mapped[str] = mapped_column(String(20), default="employee")
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ChatMessage(Base):
    """شات الفريق: قناة عامة للموظفين، قناة للإدارة، ورسائل خاصة (dm:<a>-<b>)"""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    channel: Mapped[str] = mapped_column(String(40), index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    user_name: Mapped[str] = mapped_column(String(120), default="")
    role: Mapped[str] = mapped_column(String(20), default="")
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class PushSubscription(Base):
    """جهاز مفعّل فيه إشعارات الشات (Web Push) — يوصله الإشعار حتى لو الموقع مقفل"""

    __tablename__ = "push_subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    endpoint: Mapped[str] = mapped_column(Text)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Announcement(Base):
    """تنبيه من الـ Owner يوصل لكل الفريق"""

    __tablename__ = "announcements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_name: Mapped[str] = mapped_column(String(120), default="")
    text: Mapped[str] = mapped_column(String(400))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
