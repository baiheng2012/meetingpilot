# 后端镜像：Python 3.12 精简版 + uv 依赖管理
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # 虚拟环境放在 /opt/venv，避免被 docker-compose 挂载的 ./backend:/app 覆盖
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    # 用复制而非硬链接安装包（跨文件系统时更稳定，也消除警告）
    UV_LINK_MODE=copy \
    # 把虚拟环境的 bin 目录加入 PATH：直接用 python / pytest / celery，无需 uv run
    PATH="/opt/venv/bin:$PATH"

# 从官方镜像里拷贝 uv 二进制，免去单独安装
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# 编译/运行 psycopg 所需的系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# 先只复制依赖声明文件：依赖没变时，下面这一层会命中 Docker 缓存，构建很快
COPY pyproject.toml uv.lock ./

# --frozen：严格按 uv.lock 安装，不重新解析、不修改锁文件
# --no-install-project：项目本身不是包，只装依赖
RUN uv sync --frozen --no-install-project

# 最后复制代码（开发时会被 volume 覆盖）
COPY . .
