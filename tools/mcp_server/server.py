"""
MeetingPilot MCP server(只读)。
通过 stdio 与 Claude Code 通信,工具内部调用后端的 GraphQL 接口。

重要:stdio 传输用 stdout 传协议消息,所以任何调试输出都必须写到 stderr,
否则会破坏通信。这里一律不使用 print() 输出到 stdout。
"""
import logging
import os
import sys

import httpx
from mcp.server.fastmcp import FastMCP

# 日志写到 stderr
logging.basicConfig(stream=sys.stderr, level=logging.INFO)
logger = logging.getLogger("meetingpilot-mcp")

GRAPHQL_URL = os.environ.get("MEETINGPILOT_GRAPHQL_URL", "http://localhost:8000/graphql/")
# 单次返回的转写文本上限,避免把超长文本塞满模型上下文
MAX_TRANSCRIPT_CHARS = 4000

mcp = FastMCP("meetingpilot")


def graphql(query: str, variables: dict | None = None) -> dict:
    """
    向后端发送一次 GraphQL 请求,返回 data 字段。
    出错时抛出带清晰信息的异常,FastMCP 会把它作为工具错误返回给模型。
    """
    try:
        response = httpx.post(
            GRAPHQL_URL,
            json={"query": query, "variables": variables or {}},
            timeout=30.0,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Backend request failed: {exc}. Is `docker compose up` running?") from exc

    body = response.json()
    if body.get("errors"):
        raise RuntimeError("GraphQL error: " + "; ".join(e["message"] for e in body["errors"]))
    return body["data"]


def _nodes(connection: dict | None) -> list[dict]:
    """把 Relay connection(edges/node)展开成普通列表。"""
    return [edge["node"] for edge in (connection or {}).get("edges", []) if edge and edge.get("node")]


# 注意:函数的 docstring 会作为"工具描述"发给模型,模型靠它判断何时调用,所以用英文写清楚。
@mcp.tool()
def list_meetings(limit: int = 10) -> list[dict]:
    """List the most recent meetings with id, title and processing status.
    Use this first to discover meeting ids before calling get_meeting."""
    limit = max(1, min(limit, 50))  # 限制范围,防止一次拉取过多
    data = graphql(
        """query($n: Int!) { meetings(first: $n) { edges { node { id title status createdAt } } } }""",
        {"n": limit},
    )
    return _nodes(data["meetings"])


@mcp.tool()
def get_meeting(meeting_id: str) -> dict:
    """Get one meeting by its global id: summary, decisions, action items and a truncated transcript.
    The id must come from list_meetings."""
    data = graphql(
        """query($id: ID!) {
          node(id: $id) {
            ... on MeetingNode {
              id title status summary errorMessage transcript
              decisions { edges { node { text } } }
              actionItems { edges { node { description assignee dueDate isDone } } }
            }
          }
        }""",
        {"id": meeting_id},
    )
    node = data.get("node")
    if not node:
        raise ValueError(f"No meeting found for id {meeting_id!r}")

    transcript = node.get("transcript") or ""
    return {
        "id": node["id"],
        "title": node["title"],
        "status": node["status"],
        "summary": node["summary"],
        "error_message": node["errorMessage"],
        "decisions": [d["text"] for d in _nodes(node["decisions"])],
        "action_items": _nodes(node["actionItems"]),
        # 超长转写截断并标注,让模型知道内容不完整
        "transcript": transcript[:MAX_TRANSCRIPT_CHARS]
        + ("... [truncated]" if len(transcript) > MAX_TRANSCRIPT_CHARS else ""),
    }


@mcp.tool()
def list_open_action_items(assignee: str = "") -> list[dict]:
    """List action items that are not done yet, across recent meetings.
    Optionally filter by assignee name (case-insensitive substring)."""
    data = graphql(
        """query { meetings(first: 50) { edges { node { title
            actionItems { edges { node { description assignee dueDate isDone } } } } } } }"""
    )
    results: list[dict] = []
    for meeting in _nodes(data["meetings"]):
        for item in _nodes(meeting["actionItems"]):
            if item["isDone"]:
                continue
            if assignee and assignee.lower() not in (item["assignee"] or "").lower():
                continue
            results.append({"meeting": meeting["title"], **item})
    return results


@mcp.tool()
def ask_meetings(question: str) -> dict:
    """Ask a natural-language question across all meetings (semantic search over transcripts).
    Returns an answer and the source excerpts with their distance (lower = more relevant).
    In mock mode the answer is just the retrieved excerpts."""
    data = graphql(
        """mutation($q: String!) { askQuestion(input: {question: $q}) {
            answer sources { meetingTitle text distance } } }""",
        {"q": question},
    )
    return data["askQuestion"]


if __name__ == "__main__":
    # 默认 stdio 传输
    mcp.run()
