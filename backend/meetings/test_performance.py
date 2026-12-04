"""
性能测试:断言 GraphQL 列表查询的 SQL 条数不随数据量增长。
思路:造 2 场会议统计一次条数,再增加 6 场统计一次,两者应相等。
有 N+1 问题时,数据越多 SQL 越多,测试会失败。
"""
import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from config.schema import schema
from meetings.models import ActionItem, Decision, Meeting

QUERY = """
query {
  meetings(first: 50) {
    edges { node {
      title
      actionItems { edges { node { description } } }
      decisions { edges { node { text } } }
    } }
  }
}
"""


def _make_meetings(count: int) -> None:
    """创建 count 场会议,每场带 2 条待办和 1 条决策。"""
    for i in range(count):
        meeting = Meeting.objects.create(title=f"Meeting {i}")
        ActionItem.objects.create(meeting=meeting, description="a")
        ActionItem.objects.create(meeting=meeting, description="b")
        Decision.objects.create(meeting=meeting, text="d")


def _count_queries() -> int:
    """执行查询并返回产生的 SQL 条数。"""
    with CaptureQueriesContext(connection) as ctx:
        result = schema.execute(QUERY)
    assert result.errors is None
    return len(ctx)


@pytest.mark.django_db
def test_meetings_query_count_does_not_grow_with_data():
    _make_meetings(2)
    few = _count_queries()

    _make_meetings(6)
    many = _count_queries()

    assert many == few, f"N+1 detected: {few} queries for 2 meetings, {many} for 8"
