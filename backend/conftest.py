"""pytest 全局夹具。"""
import pytest

from config.celery import app as celery_app


@pytest.fixture(autouse=True)
def celery_eager():
    """
    所有测试自动让 Celery "同步执行"：delay() 会立刻在当前进程跑完，不需要 Redis 和 worker。
    eager_propagates 设为 False：任务失败时不向测试抛异常，
    这样才能验证 on_failure 是否把会议标记成了 FAILED。
    """
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = False
    yield

import hashlib

import pytest


@pytest.fixture(autouse=True)
def fake_embeddings(monkeypatch):
    """
    用"词袋哈希"生成确定性向量替换真实模型：
    相同单词越多，向量越相似。无需下载模型，测试秒级完成。
    """
    def fake_embed_texts(texts):
        vectors = []
        for text in texts:
            vec = [0.0] * 384
            for word in text.lower().split():
                index = int(hashlib.md5(word.encode()).hexdigest(), 16) % 384
                vec[index] += 1.0
            norm = sum(x * x for x in vec) ** 0.5 or 1.0
            vectors.append([x / norm for x in vec])
        return vectors

    monkeypatch.setattr("meetings.ai.embeddings.embed_texts", fake_embed_texts)
    monkeypatch.setattr("meetings.retrieval.embed_texts", fake_embed_texts)
    monkeypatch.setattr(
        "meetings.retrieval.embed_query", lambda text: fake_embed_texts([text])[0]
    )