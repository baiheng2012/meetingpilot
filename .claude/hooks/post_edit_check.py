#!/usr/bin/env python3
"""
PostToolUse hook:Claude 编辑完文件之后运行,做快速校验。
校验失败时退出码为 2,stderr 会交给 Claude,让它立刻修复,
这样"改完不编译"的错误在当次对话里就被发现,而不是留到最后。
"""
import json
import os
import subprocess
import sys

PROJECT_DIR = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
FRONTEND_DIR = os.path.join(PROJECT_DIR, "frontend")


def run(cmd: list[str], cwd: str, timeout: int = 120) -> subprocess.CompletedProcess:
    """运行命令并捕获输出;超时视为失败,避免 hook 卡住整个会话。"""
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def check_frontend() -> int:
    """前端:先编译 Relay(会检查 graphql 标签是否合法),再做 TypeScript 类型检查。"""
    relay = run(["npm", "run", "relay"], FRONTEND_DIR)
    if relay.returncode != 0:
        print("Relay compile failed:\n" + (relay.stdout + relay.stderr)[-2000:], file=sys.stderr)
        return 2
    tsc = run(["npx", "tsc", "-b", "--noEmit"], FRONTEND_DIR)
    if tsc.returncode != 0:
        print("TypeScript check failed:\n" + (tsc.stdout + tsc.stderr)[-2000:], file=sys.stderr)
        return 2
    return 0


def check_python(file_path: str) -> int:
    """后端:只做语法检查(秒级)。完整测试需要数据库,留给 /test-backend 命令。"""
    result = run([sys.executable, "-m", "py_compile", file_path], PROJECT_DIR, timeout=30)
    if result.returncode != 0:
        print("Python syntax error:\n" + result.stderr[-2000:], file=sys.stderr)
        return 2
    return 0


def main() -> int:
    payload = json.load(sys.stdin)
    file_path: str = payload.get("tool_input", {}).get("file_path", "")

    # 前端源码(排除自动生成目录)
    if "/frontend/src/" in file_path and file_path.endswith((".ts", ".tsx")) \
            and "__generated__" not in file_path:
        return check_frontend()

    # 后端 Python 源码
    if "/backend/" in file_path and file_path.endswith(".py"):
        return check_python(file_path)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.TimeoutExpired:
        print("Check timed out; run the checks manually.", file=sys.stderr)
        sys.exit(2)
