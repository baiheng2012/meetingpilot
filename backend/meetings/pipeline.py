"""
业务编排层：把"调用 AI"和"写数据库"串起来。
故意不依赖 Celery：这样它是一个普通函数，可以被任务调用，也可以在测试、
Django shell 里直接调用。
"""
from django.db import transaction

from .ai.extraction import extract_meeting_insights
from .models import ActionItem, Decision, Meeting
from .retrieval import index_meeting


def process_meeting(meeting_id: int) -> None:
    """
    处理一场会议：提取 -> 落库 -> 状态置为 READY。
    幂等：重复执行会先清掉旧的 AI 结果再写入，所以重试或"重新处理"都安全。
    出错时直接抛异常，由调用方（Celery 任务）决定重试还是标记失败。
    """
    meeting = Meeting.objects.get(pk=meeting_id)

    # 先把状态置为 PROCESSING 并清空旧错误（重试/重新处理时也适用）
    Meeting.objects.filter(pk=meeting_id).update(
        status=Meeting.Status.PROCESSING, error_message=""
    )

    # 相对日期以会议时间为基准；没有会议时间就用创建时间
    reference_date = (meeting.scheduled_at or meeting.created_at).date()

    # 这一步最慢（网络调用），故意放在数据库事务之外，避免长时间占着数据库连接
    result = extract_meeting_insights(meeting.transcript, reference_date)

    # 所有写入放进同一个事务：要么全成功，要么全部回滚，不会出现"只写了一半"
    with transaction.atomic():
        meeting.action_items.all().delete()
        meeting.decisions.all().delete()

        Decision.objects.bulk_create(
            [Decision(meeting=meeting, text=text) for text in result.decisions]
        )
        ActionItem.objects.bulk_create(
            [
                ActionItem(
                    meeting=meeting,
                    description=item.description,
                    assignee=item.assignee or "",
                    due_date=item.due_date,
                )
                for item in result.action_items
            ]
        )

        meeting.summary = result.summary
        meeting.status = Meeting.Status.READY
        meeting.error_message = ""
        meeting.save(update_fields=["summary", "status", "error_message", "updated_at"])
        # 摘要落库成功后再建向量索引。
        # 索引失败也会抛异常，Celery 会按重试策略处理；由于整个流程幂等，重做是安全的。
        index_meeting(meeting)
