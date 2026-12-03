"""
项目配置文件。
所有敏感信息 / 环境相关配置都从环境变量读取（由 docker-compose 的 env_file 注入），
这样同一份代码可在本地、CI、生产使用不同配置。
"""
import os
from pathlib import Path

# backend/ 目录的绝对路径
BASE_DIR = Path(__file__).resolve().parent.parent

# ---------- 基础安全配置 ----------
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-insecure-key")
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# ---------- 已安装应用 ----------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # 第三方
    "corsheaders",       # 允许前端(5173端口)跨域访问后端
    "graphene_django",   # GraphQL
    "django_filters",    # GraphQL 列表过滤
    # 本项目
    "meetings",
]

# ---------- 中间件 ----------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",  # 必须放在 CommonMiddleware 之前
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---------- 数据库：PostgreSQL ----------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "meetingpilot"),
        "USER": os.environ.get("POSTGRES_USER", "meetingpilot"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
        "HOST": os.environ.get("POSTGRES_HOST", "db"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"   # 数据库统一存 UTC，展示时由前端转换
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------- GraphQL ----------
GRAPHENE = {
    # 指向总 schema 对象（稍后在 config/schema.py 中定义）
    "SCHEMA": "config.schema.schema",
}

# ---------- CORS：开发期只允许 Vite 前端 ----------
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
# ---------- Celery ----------
# 消息队列地址（docker-compose 里的 redis 服务）
CELERY_BROKER_URL = os.environ.get("REDIS_URL", "redis://redis:6379/0")
# 单个任务最长运行 5 分钟，超过会被强制终止，防止卡死占用 worker
CELERY_TASK_TIME_LIMIT = 300
# 任务执行完毕后才向 Redis 确认。worker 中途崩溃时，任务会被重新投递而不是丢失
CELERY_TASK_ACKS_LATE = True
# 每个 worker 一次只预取 1 个任务：AI 任务耗时长，预取多了会让别的 worker 空等
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
# 任务开始执行时记录 STARTED 状态，便于观察
CELERY_TASK_TRACK_STARTED = True

# ---------- Anthropic ----------
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

# ---------- AI 提供者 ----------
# mock：本地规则提取，免费，用于开发/演示/CI
# anthropic：调用 Claude API（需要 ANTHROPIC_API_KEY）
AI_PROVIDER = os.environ.get("AI_PROVIDER", "mock")
# ---------- RAG ----------
EMBEDDING_MODEL_NAME = os.environ.get(
    "EMBEDDING_MODEL_NAME", "paraphrase-multilingual-MiniLM-L12-v2"
)
EMBEDDING_DIMENSIONS = 384      # 必须与模型输出维度一致，改模型时要同步改并重新迁移
CHUNK_SIZE_CHARS = 800          # 每块大约 800 字符
CHUNK_OVERLAP_CHARS = 150       # 相邻块重叠 150 字符，避免一句话被切断后丢失上下文
RETRIEVAL_TOP_K = 5             # 每次检索返回的块数
