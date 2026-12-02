"""GraphQL 层的基础测试：验证创建会议与查询会议列表。"""
import pytest

from config.schema import schema
from meetings.models import Meeting


@pytest.mark.django_db  # 允许测试访问数据库（测试结束自动回滚）
def test_create_meeting_mutation():
    query = """
    mutation {
      createMeeting(input: {title: "Weekly sync", transcript: "Hello team"}) {
        meeting { id title }
      }
    }
    """
    result = schema.execute(query)

    assert result.errors is None
    assert result.data["createMeeting"]["meeting"]["title"] == "Weekly sync"
    assert Meeting.objects.count() == 1


@pytest.mark.django_db
def test_meetings_connection_query():
    Meeting.objects.create(title="Planning")
    Meeting.objects.create(title="Retro")

    query = """
    query {
      meetings(first: 10) {
        edges { node { title } }
      }
    }
    """
    result = schema.execute(query)

    assert result.errors is None
    titles = {edge["node"]["title"] for edge in result.data["meetings"]["edges"]}
    assert titles == {"Planning", "Retro"}
