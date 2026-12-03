"""Mock 提取器测试：验证规则能抓出决策、待办、负责人与相对日期。"""
from datetime import date

from meetings.ai.extraction import extract_meeting_insights

TRANSCRIPT = """\
Alice: Thanks everyone for joining. Today we need to decide on the pricing change.
Bob: Our costs went up about 8% this year, so I propose we raise the price by 10%.
Carol: I'm fine with that, but we should notify existing customers first.
Alice: Agreed. Decision made: we raise prices by 10% effective January 1st.
Alice: Bob, please update the pricing page by next Friday.
Carol: I'll draft the customer email and send it out before the end of this month.
"""


def test_mock_extracts_everything(settings):
    settings.AI_PROVIDER = "mock"
    # 2026-12-02 是星期三，所以 "next Friday" 应解析为 2026-12-04
    result = extract_meeting_insights(TRANSCRIPT, date(2026, 12, 2))

    assert result.summary.startswith("[MOCK]")
    assert any("Decision made" in d for d in result.decisions)

    by_assignee = {item.assignee: item for item in result.action_items}
    assert by_assignee["Bob"].due_date == date(2026, 12, 4)
    assert "Carol" in by_assignee  # "I'll ..." 归属给说话人
