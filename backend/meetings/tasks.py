"""
Celery 任务：把 pipeline.process_meeting 包装成异步任务，并定义重试策略。
"""
import anthropic
from celery import Task, shared_task
from django.db import transaction

from .ai.extraction import ExtractionError
from .models import Meeting
from .pipeline import process_meeting

# 可重试的"临时性"错误：网络问题、超时、限流(429)、服务端错误(5xx/529过载)、模型输出不合格。
# 其余错误（如 ValueError、API key 未配置、401 鉴权失败）重试也没用，直接失败。
RETRYABLE_EXCEPTIONS = (
    anthropic.APIConnectionError,   # 含 APITimeoutError
    anthropic.RateLimitError,
    anthropic.InternalServerError,
    ExtractionError,
)


class MeetingTask(Task):
    """自定义任务基类：在任务"最终失败"时把会议标记为 FAILED。"""

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        # 注意：只有重试次数耗尽或遇到不可重试错误时才会走到这里，
        # 重试过程中不会触发，所以重试期间状态仍是 PROCESSING。
        meeting_id = args[0]
        Meeting.objects.filter(pk=meeting_id).update(
            status=Meeting.Status.FAILED,
            error_message=f"{type(exc).__name__}: {exc}"[:1000],  # 截断，避免超长
        )


@shared_task(
    bind=True,
    base=MeetingTask,
    autoretry_for=RETRYABLE_EXCEPTIONS,  # 遇到这些异常自动重试
    retry_backoff=True,                  # 指数退避：约 1s、2s、4s...
    retry_backoff_max=60,                # 退避间隔上限 60 秒
    retry_jitter=True,                   # 加随机抖动，避免大量任务同时重试再次撞限流
    max_retries=3,                       # 最多重试 3 次（共执行 4 次）
)
def process_meeting_task(self, meeting_id: int) -> None:
    """异步处理一场会议。参数只传 id（不传对象），因为任务参数要序列化进 Redis。"""
    process_meeting(meeting_id)


def enqueue_meeting_processing(meeting: Meeting) -> None:
    """
    把会议加入处理队列。
    1) 立刻把状态置为 PROCESSING，前端马上能显示"处理中"。
    2) 用 transaction.on_commit 延迟到数据库事务提交后再投递任务。
       如果直接 delay()，worker 可能比事务提交更快，查不到刚创建的会议（经典竞态）。
    """
    Meeting.objects.filter(pk=meeting.pk).update(status=Meeting.Status.PROCESSING)
    transaction.on_commit(lambda: process_meeting_task.delay(meeting.pk))
