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
