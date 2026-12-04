#!/usr/bin/env python3
"""
PreToolUse hook:在 Claude 编辑/写文件之前运行。
Claude Code 会把本次工具调用的信息以 JSON 通过 stdin 传进来。
退出码约定:0 = 放行;2 = 阻止本次调用,stderr 的内容会反馈给 Claude,它会据此改变做法。
"""
import json
import sys

# 禁止直接修改的路径片段:密钥、锁文件、自动生成的文件
PROTECTED_PARTS = [
    ".env",                       # 含密钥(.env.example 例外,下面单独处理)
    "uv.lock",
    "package-lock.json",
    "src/__generated__/",         # Relay 编译产物,应通过 npm run relay 重新生成
    "backend/schema.graphql",     # 应通过 graphql_schema 命令导出
]


def main() -> int:
    payload = json.load(sys.stdin)
    file_path: str = payload.get("tool_input", {}).get("file_path", "")

    # .env.example 是模板,允许修改
    if file_path.endswith(".env.example"):
        return 0

    for part in PROTECTED_PARTS:
        # 用 endswith 处理 ".env" 这种文件名,用 in 处理目录片段
        if file_path.endswith(part) or part in file_path:
            print(
                f"Blocked: '{file_path}' is protected ({part}). "
                "Regenerate it with the documented command instead of editing it by hand.",
                file=sys.stderr,
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
