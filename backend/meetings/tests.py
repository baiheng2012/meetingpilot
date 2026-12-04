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


from graphql_relay import to_global_id

from meetings.models import ActionItem


@pytest.mark.django_db
def test_toggle_action_item_mutation():
    meeting = Meeting.objects.create(title="Sync")
    item = ActionItem.objects.create(meeting=meeting, description="Write docs")
    # 前端传的是 Relay 全局 ID,而不是数据库主键
    global_id = to_global_id("ActionItemNode", item.pk)

    mutation = """
    mutation($id: ID!) {
      toggleActionItem(input: {id: $id}) {
        actionItem { isDone }
      }
    }
    """
    result = schema.execute(mutation, variable_values={"id": global_id})

    assert result.errors is None
    assert result.data["toggleActionItem"]["actionItem"]["isDone"] is True
    item.refresh_from_db()
    assert item.is_done is True

    # 再点一次应取消勾选
    schema.execute(mutation, variable_values={"id": global_id})
    item.refresh_from_db()
    assert item.is_done is False
