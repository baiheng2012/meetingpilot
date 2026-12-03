"""
Mock 提取器：用简单规则从转写中提取摘要 / 决策 / 待办。
不调用任何外部 API，完全免费，结果确定（同样输入永远同样输出）。
它的质量远不如 Claude，目的是让整个产品流程（异步、落库、前端展示）先跑通。
"""
import re
from datetime import date, timedelta

from .extraction import ActionItemData, ExtractionResult

# 匹配"说话人: 内容"这种转写格式，例如 "Alice: Thanks everyone."
SPEAKER_RE = re.compile(r"^([A-Z][\w .'-]{0,30}):\s*(.+)$")

# 决策关键词：decide / decided / decision / agreed
DECISION_RE = re.compile(r"\b(decid\w*|decision|agreed?)\b", re.IGNORECASE)

# 待办关键词：please / I'll / I will / action item / todo / need(s) to / should
ACTION_RE = re.compile(
    r"\b(please|i'll|i will|action item|todo|needs? to|should)\b", re.IGNORECASE
)

# "Bob, please ..." 这种直接点名的写法，用来提取负责人
ADDRESSED_RE = re.compile(r"^([A-Z][a-z]+),\s*please\b")

# 日期表达
ISO_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
NEXT_WEEKDAY_RE = re.compile(
    r"\bnext (monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", re.IGNORECASE
)
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def _split_lines(transcript: str) -> list[tuple[str | None, str]]:
    """
    把转写拆成 (说话人, 单句) 列表。
    先按行拆，去掉"说话人:"前缀，再按句末标点拆成句子。
    """
    pairs: list[tuple[str | None, str]] = []
    for raw_line in transcript.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        speaker = None
        match = SPEAKER_RE.match(line)
        if match:
            speaker, line = match.group(1), match.group(2)
        # 在 . ! ? 之后的空白处切句
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            sentence = sentence.strip()
            if sentence:
                pairs.append((speaker, sentence))
    return pairs


def _parse_due_date(sentence: str, reference_date: date) -> date | None:
    """从句子里解析截止日期：支持 YYYY-MM-DD、tomorrow、next <weekday>。"""
    iso = ISO_DATE_RE.search(sentence)
    if iso:
        try:
            return date.fromisoformat(iso.group(1))
        except ValueError:
            return None
    if re.search(r"\btomorrow\b", sentence, re.IGNORECASE):
        return reference_date + timedelta(days=1)
    weekday = NEXT_WEEKDAY_RE.search(sentence)
    if weekday:
        target = WEEKDAYS.index(weekday.group(1).lower())
        # 距离下一个该星期几的天数；同一天则算下周（用 or 7 处理 0）
        days_ahead = (target - reference_date.weekday()) % 7 or 7
        return reference_date + timedelta(days=days_ahead)
    return None


def extract_with_mock(transcript: str, reference_date: date) -> ExtractionResult:
    """规则提取入口，返回与 Claude 版本相同结构的 ExtractionResult。"""
    pairs = _split_lines(transcript)

    # 摘要：取前 3 句，加上明显的 [MOCK] 标记，避免把它误认为真实 AI 结果
    head = " ".join(sentence for _, sentence in pairs[:3]) or transcript.strip()[:200]
    summary = f"[MOCK] {head}"[:600]

    decisions: list[str] = []
    action_items: list[ActionItemData] = []

    for speaker, sentence in pairs:
        # 少于 4 个词的短句（如单独一句 "Agreed."）信息量不足，跳过
        if len(sentence.split()) < 4:
            continue

        if DECISION_RE.search(sentence) and sentence not in decisions:
            decisions.append(sentence)

        if ACTION_RE.search(sentence):
            addressed = ADDRESSED_RE.match(sentence)
            if addressed:
                assignee = addressed.group(1)              # "Bob, please ..." -> Bob
            elif re.search(r"\bi('ll| will)\b", sentence, re.IGNORECASE):
                assignee = speaker                          # "I'll ..." -> 说话人自己
            else:
                assignee = None
            action_items.append(
                ActionItemData(
                    description=sentence,
                    assignee=assignee,
                    due_date=_parse_due_date(sentence, reference_date),
                )
            )

    return ExtractionResult(
        summary=summary, decisions=decisions, action_items=action_items
    )
