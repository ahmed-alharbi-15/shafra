from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, select, text

from .config import get_settings
from .database import Base, SessionLocal, engine
from .models import SCHEMA_VERSION, AppMeta, User, Work
from .routers import auth, contact, income, people, tasks, works
from .security import hash_password

settings = get_settings()

OLD_TABLES = ["task_items", "tasks", "payments", "income", "works", "users", "app_meta"]


def migrate_schema() -> None:
    """يجهّز الجداول بدون ما يمسح بيانات.
    الاستثناء الوحيد: قاعدة قديمة جدًا (نسخة 1 فيها users.is_admin) تنمسح مرة وحدة وتنشأ من جديد."""
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    if "users" in tables and "is_admin" in {c["name"] for c in insp.get_columns("users")}:
        with engine.begin() as conn:
            for t in OLD_TABLES:
                if t in tables:
                    conn.execute(text(f'DROP TABLE IF EXISTS "{t}" CASCADE' if engine.dialect.name == "postgresql" else f'DROP TABLE IF EXISTS "{t}"'))
    Base.metadata.create_all(bind=engine)
    # أعمدة أضيفت بعد النسخة 2: نضيفها للجدول الموجود بدل مسحه
    cols = {c["name"] for c in inspect(engine).get_columns("users")}
    ts = "TIMESTAMP WITH TIME ZONE" if engine.dialect.name == "postgresql" else "DATETIME"
    task_cols = {c["name"] for c in inspect(engine).get_columns("tasks")}
    ob_cols = {c["name"] for c in inspect(engine).get_columns("obligations")}
    req_cols = {c["name"] for c in inspect(engine).get_columns("contact_requests")}
    ag_cols = {c["name"] for c in inspect(engine).get_columns("agents")}
    msg_cols = {c["name"] for c in inspect(engine).get_columns("agent_messages")}
    with engine.begin() as conn:
        if "assignee2_id" not in task_cols:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN assignee2_id INTEGER"))
        if "seen_at" not in task_cols:
            conn.execute(text(f"ALTER TABLE tasks ADD COLUMN seen_at {ts}"))
        if "seen_by" not in task_cols:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN seen_by VARCHAR(120) DEFAULT ''"))
        if "link" not in task_cols:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN link VARCHAR(500)"))
        if "folder_id" not in task_cols:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN folder_id INTEGER"))
        for col, typ in (("title", "VARCHAR(60) DEFAULT ''"), ("quote", "VARCHAR(300) DEFAULT ''"),
                         ("traits", "JSON"), ("color", "VARCHAR(9) DEFAULT '#B8F34A'"),
                         ("room_seen", "INTEGER DEFAULT 0"), ("room_done", "INTEGER DEFAULT 0")):
            if col not in ag_cols:
                conn.execute(text(f"ALTER TABLE agents ADD COLUMN {col} {typ}"))
        if "fired" not in msg_cols:
            conn.execute(text("ALTER TABLE agent_messages ADD COLUMN fired JSON"))
        if "agent" not in req_cols:
            conn.execute(text("ALTER TABLE contact_requests ADD COLUMN agent VARCHAR(40) DEFAULT ''"))
        if "currency" not in ob_cols:  # الالتزامات القديمة انكتبت بالريال
            conn.execute(text("ALTER TABLE obligations ADD COLUMN currency VARCHAR(3) DEFAULT 'SAR'"))
        if "last_login_at" not in cols:
            conn.execute(text(f"ALTER TABLE users ADD COLUMN last_login_at {ts}"))
        if "is_active" not in cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT TRUE NOT NULL" if engine.dialect.name == "postgresql" else "ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT 1 NOT NULL"))
        if "staff_note" not in cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN staff_note TEXT DEFAULT ''"))
        if engine.dialect.name == "postgresql":  # الصور المرفوعة أطول من 500 حرف
            conn.execute(text("ALTER TABLE works ALTER COLUMN image_url TYPE TEXT"))
    # «مشاريع طلاب» انشالت من الموقع: الأعمال اللي نوعها طلاب بس تنحذف، والباقي ينشال منها النوع
    with SessionLocal() as db:
        for w in db.scalars(select(Work)).all():
            if "student" in (w.cats or []):
                rest = [c for c in w.cats if c != "student"]
                if rest:
                    w.cats = rest
                else:
                    db.delete(w)
        db.execute(text("UPDATE income SET cat = 'site' WHERE cat = 'student'"))
        db.execute(text("UPDATE contact_requests SET kind = 'other' WHERE kind = 'student'"))
        db.commit()
    tasks.seed_agents()
    with SessionLocal() as db:
        row = db.get(AppMeta, "schema_version")
        if row is None:
            db.add(AppMeta(key="schema_version", value=SCHEMA_VERSION))
        else:
            row.value = SCHEMA_VERSION
        db.commit()


def seed_owners() -> None:
    """يتأكد إن حسابات الـ Owner رتبتها owner. الحساب ينشأ من متغيرات البيئة (لو فيها باسورد)،
    أو بسكربت python -m app.set_owner_password (الأسماء والإيميلات في owners.json)."""
    profiles = settings.owner_profiles
    with SessionLocal() as db:
        for email, password, name in settings.owners:
            name = (profiles.get(email) or {}).get("name") or name
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                db.add(User(name=name, email=email, hashed_password=hash_password(password), role="owner"))
            elif user.role != "owner":
                user.role = "owner"
        for email in profiles:
            user = db.scalar(select(User).where(User.email == email))
            if user is not None and user.role != "owner":
                user.role = "owner"
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    migrate_schema()
    seed_owners()
    yield


app = FastAPI(title=settings.APP_NAME, version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    """يرجع أول خطأ كرسالة عربية واضحة بدل قائمة إنجليزي"""
    first = exc.errors()[0] if exc.errors() else {}
    field = str(first.get("loc", ["", ""])[-1])
    msg = str(first.get("msg", ""))
    if msg.startswith("Value error, "):
        detail = msg.replace("Value error, ", "")
    else:
        detail = {
            "email": "الإيميل مو صحيح.",
            "newEmail": "الإيميل مو صحيح.",
            "password": "كلمة المرور لازم 8 خانات أو أكثر.",
            "newPassword": "كلمة المرور الجديدة لازم 8 خانات أو أكثر.",
            "name": "اكتب اسمك.",
            "amount": "اكتب مبلغ أكبر من صفر.",
            "title": "اكتب عنوان المهمة.",
        }.get(field, "البيانات المرسلة مو صحيحة.")
    return JSONResponse(status_code=422, content={"detail": detail, "field": field})


app.include_router(auth.router)
app.include_router(people.router)
app.include_router(tasks.router)
app.include_router(tasks.duet_router)
app.include_router(tasks.mcp_router)
app.include_router(tasks.agents_router)
app.include_router(income.router)
app.include_router(income.obligations_router)
app.include_router(works.router)
app.include_router(contact.router)


@app.get("/", tags=["Health"])
def root():
    return {"name": settings.APP_NAME, "status": "ok", "version": "2", "docs": "/docs"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
