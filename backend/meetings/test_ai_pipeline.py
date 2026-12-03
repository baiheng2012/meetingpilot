"""
AI 管线测试。全部用假数据替代真实 API 调用：
快速、免费、结果稳定，CI 里也能跑。
"""
from datetime import date
from types import SimpleNamespace

import pytest

from config.schema import schema
from meetings.ai import extraction
from meetings.ai.extraction import ExtractionError, ExtractionResult
from meetings.models import Meeting
from meetings.tasks import process_meeting_task

FAKE_RESULT = ExtractionResult.model_validate(
    {
        "summary": "The team agreed to raise prices by 10%.",
        "decisions": ["Raise the price by 10% starting next month"],
        "action_items": [
            {"description": "Update the pricing page", "assignee": "Alice", "due_date": "2026-12-10"},
            {"description": "Email existing customers", "assignee": None, "due_date": None},
        ],
    }
)


def make_fake_client(tool_input):
    """构造一个假的 Anthropic 客户端，messages.create 返回包含 tool_use 块的响应。"""
    block = SimpleNamespace(type="tool_use", name="record_meeting_insights", input=tool_input)
    response = SimpleNamespace(content=[block])
    messages = SimpleNamespace(create=lambda **kwargs: response)
    return SimpleNamespace(messages=messages)


# ---------- extraction 层 ----------
def test_extraction_parses_tool_output(monkeypatch,settings):
    settings.AI_PROVIDER = "anthropic"      
    fake_input = {
        "summary": "Short summary",
        "decisions": ["Ship on Friday"],
        "action_items": [{"description": "Write docs", "assignee": "Bob", "due_date": "2026-12-05"}],
    }
    monkeypatch.setattr(extraction, "_get_client", lambda: make_fake_client(fake_input))

    result = extraction.extract_meeting_insights("some transcript", date(2026, 12, 1))

    assert result.summary == "Short summary"
    assert result.action_items[0].due_date == date(2026, 12, 5)


def test_extraction_rejects_invalid_output(monkeypatch,settings):
    # summary 缺失 -> 校验失败 -> 应抛出可重试的 ExtractionError
    settings.AI_PROVIDER = "anthropic"  
    bad_input = {"decisions": [], "action_items": []}
    monkeypatch.setattr(extraction, "_get_client", lambda: make_fake_client(bad_input))

    with pytest.raises(ExtractionError):
        extraction.extract_meeting_insights("some transcript", date(2026, 12, 1))


def test_extraction_rejects_empty_transcript():
    with pytest.raises(ValueError):
        extraction.extract_meeting_insights("   ", date(2026, 12, 1))


# ---------- pipeline + task 层 ----------
@pytest.mark.django_db
def test_task_success_writes_results(monkeypatch):
    monkeypatch.setattr(
        "meetings.pipeline.extract_meeting_insights", lambda transcript, reference_date: FAKE_RESULT
    )
    meeting = Meeting.objects.create(title="Pricing", transcript="We will raise prices.")

    process_meeting_task.delay(meeting.pk)

    meeting.refresh_from_db()
    assert meeting.status == Meeting.Status.READY
    assert meeting.summary.startswith("The team agreed")
    assert meeting.decisions.count() == 1
    assert meeting.action_items.count() == 2


@pytest.mark.django_db
def test_task_is_idempotent(monkeypatch):
    """连续处理两次，结果不应翻倍。"""
    monkeypatch.setattr(
        "meetings.pipeline.extract_meeting_insights", lambda transcript, reference_date: FAKE_RESULT
    )
    meeting = Meeting.objects.create(title="Pricing", transcript="We will raise prices.")

    process_meeting_task.delay(meeting.pk)
    process_meeting_task.delay(meeting.pk)

    assert meeting.action_items.count() == 2


@pytest.mark.django_db
def test_task_failure_marks_meeting_failed(monkeypatch):
    def boom(transcript, reference_date):
        raise ValueError("bad input")  # ValueError 不可重试，应直接失败

    monkeypatch.setattr("meetings.pipeline.extract_meeting_insights", boom)
    meeting = Meeting.objects.create(title="Broken", transcript="text")

    process_meeting_task.delay(meeting.pk)

    meeting.refresh_from_db()
    assert meeting.status == Meeting.Status.FAILED
    assert "bad input" in meeting.error_message


# ---------- GraphQL 层 ----------
@pytest.mark.django_db
def test_create_meeting_mutation_triggers_processing(monkeypatch, django_capture_on_commit_callbacks):
    monkeypatch.setattr(
        "meetings.pipeline.extract_meeting_insights", lambda transcript, reference_date: FAKE_RESULT
    )
    mutation = """
    mutation {
      createMeeting(input: {title: "Pricing", transcript: "We will raise prices."}) {
        meeting { id status }
      }
    }
    """
    # 测试默认包在事务里，on_commit 回调不会自动触发；
    # 这个夹具会捕获并执行它们，模拟"事务提交后投递任务"
    with django_capture_on_commit_callbacks(execute=True):
        result = schema.execute(mutation)

    assert result.errors is None
    meeting = Meeting.objects.get()
    assert meeting.status == Meeting.Status.READY
    assert meeting.action_items.count() == 2
