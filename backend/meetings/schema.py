"""
meetings 模块的 GraphQL 定义：类型(Node)、查询(Query)、变更(Mutation)。
采用 Relay 规范，前端 Relay 可直接消费。
"""
import graphene
from graphene import relay
from graphene_django import DjangoObjectType
from graphene_django.filter import DjangoFilterConnectionField
from .tasks import enqueue_meeting_processing
from .qa import answer_question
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
    """创建会议；若带有转写文本，则自动进入 AI 处理队列。"""

    class Input:
        title = graphene.String(required=True)
        transcript = graphene.String(required=False)

    meeting = graphene.Field(MeetingNode)

    @classmethod
    def mutate_and_get_payload(cls, root, info, title, transcript="", **kwargs):
        title = title.strip()
        if not title:
            raise Exception("Title must not be empty")
        transcript = transcript or ""

        meeting = Meeting.objects.create(title=title, transcript=transcript)
        # 有实际内容才处理；空转写不入队，保持 CREATED 状态
        if transcript.strip():
            enqueue_meeting_processing(meeting)
            meeting.refresh_from_db()  # 取回刚更新的 PROCESSING 状态返回给前端
        return CreateMeeting(meeting=meeting)


class ReprocessMeeting(relay.ClientIDMutation):
    """对已有会议重新跑一遍 AI（失败后重试、或想换个模型时使用）。"""

    class Input:
        id = graphene.ID(required=True)  # Relay 全局 ID

    meeting = graphene.Field(MeetingNode)

    @classmethod
    def mutate_and_get_payload(cls, root, info, id, **kwargs):
        meeting = relay.Node.get_node_from_global_id(info, id, only_type=MeetingNode)
        if meeting is None:
            raise Exception("Meeting not found")
        if not meeting.transcript.strip():
            raise Exception("Meeting has no transcript to process")
        enqueue_meeting_processing(meeting)
        meeting.refresh_from_db()
        return ReprocessMeeting(meeting=meeting)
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


class SourceChunk(graphene.ObjectType):
    """一条引用来源：片段文本 + 来自哪场会议 + 相似度距离。"""
    meeting_id = graphene.ID()
    meeting_title = graphene.String()
    text = graphene.String()
    distance = graphene.Float()


class AskQuestion(relay.ClientIDMutation):
    """跨会议提问。返回回答和引用来源。"""

    class Input:
        question = graphene.String(required=True)

    answer = graphene.String()
    sources = graphene.List(SourceChunk)

    @classmethod
    def mutate_and_get_payload(cls, root, info, question, **kwargs):
        result = answer_question(question)
        sources = [
            SourceChunk(
                # 转成 Relay 全局 ID，前端可直接拿去查询会议
                meeting_id=relay.Node.to_global_id("MeetingNode", c.meeting_id),
                meeting_title=c.meeting.title,
                text=c.text,
                distance=c.distance,
            )
            for c in result.sources
        ]
        return AskQuestion(answer=result.text, sources=sources)




class Mutation(graphene.ObjectType):
    create_meeting = CreateMeeting.Field()
    reprocess_meeting = ReprocessMeeting.Field()
    toggle_action_item = ToggleActionItem.Field()
    ask_question = AskQuestion.Field()