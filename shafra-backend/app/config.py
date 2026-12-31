import json
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Shafra API"
    # Render يعطيك DATABASE_URL لما تربط قاعدة البيانات
    DATABASE_URL: str = "sqlite:///./shafra.db"
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # يوم
    REMEMBER_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 30  # «تذكرني»: 30 يوم
    # روابط الموقع المسموح لها، مفصولة بفاصلة
    CORS_ORIGINS: str = "http://localhost:5500,http://127.0.0.1:5500"

    # الـ Owner الأول (أحمد) — ينشأ تلقائي أول ما يشتغل السيرفر
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""
    ADMIN_NAME: str = "أحمد الحربي"

    # الـ Owner الثاني (نايف) — اختياري
    OWNER2_EMAIL: str = ""
    OWNER2_PASSWORD: str = ""
    OWNER2_NAME: str = "نايف الحربي"

    # إشعارات الإيميل (اختياري): لو ما انضبطت ما يرسل شي ولا يكسر الموقع
    SMTP_HOST: str = ""
    SMTP_PORT: int = 465  # 465 = SSL، 587 = STARTTLS
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SITE_URL: str = "https://shfraah.com"  # لروابط الدعوات في الإيميل
    NOTIFY_EMAIL: str = ""  # يوصله إيميل عند كل طلب جديد من صفحة تواصل

    # Claude Duet (مساعد الأونرز): مفتاح Claude API يتحط في متغيرات البيئة على Render فقط
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-4-5"
    # ربط Claude كـ connector (مجاني ضمن اشتراكك): نص سري طويل، رابط الـ connector يصير /mcp/<MCP_SECRET>
    MCP_SECRET: str = ""

    @property
    def database_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+psycopg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def cors_origins(self) -> list[str]:
        # الدومين الرسمي مسموح دايم، حتى لو ما انضاف في متغيرات Render
        always = ["https://shfraah.com", "https://www.shfraah.com", "https://shafra-taupe.vercel.app"]
        extra = [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return list(dict.fromkeys(always + extra))

    @property
    def owner_profiles(self) -> dict[str, dict]:
        """الـ Owners المعروفين (owners.json): الإيميل والاسم بدون باسورد. الباسورد ينحط بسكربت set_owner_password."""
        try:
            data = json.loads((Path(__file__).resolve().parent.parent / "owners.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {str(o["email"]).strip().lower(): o for o in data if isinstance(o, dict) and o.get("email")}

    def is_owner_email(self, email: str) -> bool:
        e = email.strip().lower()
        return e in self.owner_profiles or e in {x[0] for x in self.owners}

    @property
    def owners(self) -> list[tuple[str, str, str]]:
        out = []
        for email, pw, name in (
            (self.ADMIN_EMAIL, self.ADMIN_PASSWORD, self.ADMIN_NAME),
            (self.OWNER2_EMAIL, self.OWNER2_PASSWORD, self.OWNER2_NAME),
        ):
            if email.strip() and pw:
                out.append((email.strip().lower(), pw, name.strip() or email))
        return out


@lru_cache
def get_settings() -> Settings:
    return Settings()


def send_mail(to: str, subject: str, body: str) -> None:
    """يرسل إيميل نصي. يتجاهل بهدوء لو الإعدادات ناقصة أو صار خطأ (يستخدم كمهمة خلفية)."""
    import smtplib
    import ssl
    from email.message import EmailMessage

    s = get_settings()
    if not (s.SMTP_HOST and s.SMTP_USER and s.SMTP_PASSWORD and to):
        return
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = s.SMTP_FROM or s.SMTP_USER
        msg["To"] = to
        msg.set_content(body)
        if s.SMTP_PORT == 465:
            with smtplib.SMTP_SSL(s.SMTP_HOST, s.SMTP_PORT, context=ssl.create_default_context(), timeout=15) as srv:
                srv.login(s.SMTP_USER, s.SMTP_PASSWORD)
                srv.send_message(msg)
        else:
            with smtplib.SMTP(s.SMTP_HOST, s.SMTP_PORT, timeout=15) as srv:
                srv.starttls(context=ssl.create_default_context())
                srv.login(s.SMTP_USER, s.SMTP_PASSWORD)
                srv.send_message(msg)
    except Exception:
        pass
