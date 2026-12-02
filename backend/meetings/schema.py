"""
meetings 模块的 GraphQL 定义：类型(Node)、查询(Query)、变更(Mutation)。
采用 Relay 规范，前端 Relay 可直接消费。
"""
import graphene
from graphene import relay
from graphene_django import DjangoObjectType
from graphene_django.filter import DjangoFilterConnectionField

from .models import ActionItem, Decision, Meeting


# ====================== 类型定义（Node） ======================
class DecisionNode(DjangoObjectType):
    """Decision 的 GraphQL 类型。interfaces=(relay.Node,) 使其拥有全局 ID。"""

    class Meta:
        model = Decision
        fields = ("id", "text", "created_at", "meeting")
        interfaces = (relay.Node,)


class ActionItemNode(DjangoObjectType):
    class Meta:
        model = ActionItem
        fields = ("id", "description", "assignee", "due_date", "is_done", "created_at", "meeting")
        interfaces = (relay.Node,)
        # filter_fields 让该类型作为列表时支持过滤，例如 actionItems(isDone: false)
        filter_fields = ["is_done"]


class MeetingNode(DjangoObjectType):
    class Meta:
        model = Meeting
        # 注意：action_items / decisions 是反向关系，需显式列出。
        # 由于对方类型是 Relay Node，它们会自动变成 Connection（分页列表）。
        fields = (
            "id", "title", "scheduled_at", "transcript", "summary",
            "status", "error_message", "created_at", "updated_at",
            "action_items", "decisions",
        )
        interfaces = (relay.Node,)
        # 支持 meetings(title_Icontains: "sync", status: READY) 这类过滤
        filter_fields = {
            "title": ["icontains"],
            "status": ["exact"],
        }


# ====================== 查询 ======================
class Query(graphene.ObjectType):
    """本模块贡献的查询入口，会被 config/schema.py 合并进总 Query。"""

    # Relay 规范要求的通用入口：按全局 ID 取任意对象（Relay 刷新数据时会用到）
    node = relay.Node.Field()

    # 单个会议：meeting(id: "TWVldGluZ05vZGU6MQ==")
    meeting = relay.Node.Field(MeetingNode)

    # 会议列表（Connection 分页 + 过滤）：meetings(first: 10, after: "...")
    meetings = DjangoFilterConnectionField(MeetingNode)


# ====================== 变更 ======================
class CreateMeeting(relay.ClientIDMutation):
    """创建会议。ClientIDMutation 自动提供 input 包装和 clientMutationId。"""

    class Input:
        title = graphene.String(required=True)
        transcript = graphene.String(required=False)

    # 返回值（payload）
    meeting = graphene.Field(MeetingNode)

    @classmethod
    def mutate_and_get_payload(cls, root, info, title, transcript="", **kwargs):
        title = title.strip()
        if not title:
            # 抛出异常会被 GraphQL 转换成 errors 字段返回给前端
            raise Exception("Title must not be empty")
        meeting = Meeting.objects.create(title=title, transcript=transcript or "")
        return CreateMeeting(meeting=meeting)


class ToggleActionItem(relay.ClientIDMutation):
    """切换待办的完成状态（勾选/取消勾选）。"""

    class Input:
        id = graphene.ID(required=True)  # 前端传的是 Relay 全局 ID，不是数据库主键

    action_item = graphene.Field(ActionItemNode)

    @classmethod
    def mutate_and_get_payload(cls, root, info, id, **kwargs):
        # 把全局 ID 解码并取出对应对象；only_type 确保 ID 确实属于 ActionItemNode
        item = relay.Node.get_node_from_global_id(info, id, only_type=ActionItemNode)
        if item is None:
            raise Exception("Action item not found")
        item.is_done = not item.is_done
        item.save(update_fields=["is_done"])
        return ToggleActionItem(action_item=item)


class Mutation(graphene.ObjectType):
    create_meeting = CreateMeeting.Field()
    toggle_action_item = ToggleActionItem.Field()
