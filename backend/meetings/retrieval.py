"""
检索层：为会议建立索引、按语义搜索片段。
与 AI 提供者无关：mock 和 Claude 两种模式共用同一套检索。
"""
from django.conf import settings
from django.db import transaction
from pgvector.django import CosineDistance

from .ai.chunking import split_into_chunks
from .ai.embeddings import embed_query, embed_texts
from .models import Meeting, TranscriptChunk


def index_meeting(meeting: Meeting) -> int:
    """
    为一场会议重建向量索引，返回写入的片段数。
    幂等：先删旧片段再写新片段，重复调用安全。
    """
    chunks = split_into_chunks(
        meeting.transcript,
        chunk_size=settings.CHUNK_SIZE_CHARS,
        overlap=settings.CHUNK_OVERLAP_CHARS,
    )
    # 耗时的向量计算放在事务之外
    vectors = embed_texts(chunks)

    with transaction.atomic():
        meeting.chunks.all().delete()
        TranscriptChunk.objects.bulk_create(
            [
                TranscriptChunk(meeting=meeting, position=i, text=text, embedding=vec)
                for i, (text, vec) in enumerate(zip(chunks, vectors))
            ]
        )
    return len(chunks)


def search_chunks(question: str, top_k: int | None = None) -> list[TranscriptChunk]:
    """
    语义检索：返回与问题最相似的片段（最相似的在前）。
    每个结果带有 .distance 属性（余弦距离，越小越相似）。
    """
    top_k = top_k or settings.RETRIEVAL_TOP_K
    query_vector = embed_query(question)
    return list(
        TranscriptChunk.objects.select_related("meeting")  # 一次 JOIN 取回会议，避免 N+1
        .annotate(distance=CosineDistance("embedding", query_vector))
        .order_by("distance")[:top_k]
    )
