"""
数据模型。
Meeting（会议）是核心实体；ActionItem（待办）与 Decision（决策）由 AI 从转写文本中提取，
都通过外键归属于某个会议。
"""
from django.db import models


class Meeting(models.Model):
    """一场会议：保存转写原文、AI 生成的摘要，以及处理状态。"""

    class Status(models.TextChoices):
        # 状态机：CREATED -> PROCESSING -> READY（或 FAILED）
        CREATED = "created", "Created"         # 刚创建，尚未处理
        PROCESSING = "processing", "Processing"  # AI 管线处理中
        READY = "ready", "Ready"               # 处理完成
        FAILED = "failed", "Failed"            # 处理失败（原因见 error_message）

    title = models.CharField(max_length=255)
    scheduled_at = models.DateTimeField(null=True, blank=True)  # 会议时间，可为空
    transcript = models.TextField(blank=True, default="")       # 转写原文
    summary = models.TextField(blank=True, default="")          # AI 摘要
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED,
        db_index=True,  # 经常按状态过滤，加索引
    )
    error_message = models.TextField(blank=True, default="")    # 失败原因，便于排查
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]  # 默认最新的在前

    def __str__(self) -> str:
        return self.title


class ActionItem(models.Model):
    """待办事项：由 AI 从会议中提取，可手动勾选完成。"""

    meeting = models.ForeignKey(
        Meeting,
        on_delete=models.CASCADE,        # 会议删除时，待办一起删除
        related_name="action_items",     # 反向访问：meeting.action_items.all()
    )
    description = models.TextField()
    assignee = models.CharField(max_length=255, blank=True, default="")  # 负责人（可能为空）
    due_date = models.DateField(null=True, blank=True)
    is_done = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return self.description[:50]


class Decision(models.Model):
    """决策：会议中做出的明确结论。"""

    meeting = models.ForeignKey(
        Meeting,
        on_delete=models.CASCADE,
        related_name="decisions",
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return self.text[:50]
from pgvector.django import HnswIndex, VectorField  # 建议把这行挪到文件顶部 import 区


class TranscriptChunk(models.Model):
    """转写片段及其向量，用于语义检索。"""

    meeting = models.ForeignKey(
        Meeting, on_delete=models.CASCADE, related_name="chunks"
    )
    position = models.PositiveIntegerField()      # 片段在转写中的顺序
    text = models.TextField()
    # 384 维向量，维度必须与 settings.EMBEDDING_DIMENSIONS 一致
    embedding = VectorField(dimensions=384)

    class Meta:
        ordering = ["meeting_id", "position"]
        indexes = [
            # HNSW 近似最近邻索引，数据量大时检索仍然很快；
            # vector_cosine_ops 表示按余弦距离建索引
            HnswIndex(
                name="chunk_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            )
        ]

    def __str__(self) -> str:
        return f"{self.meeting_id}#{self.position}"
