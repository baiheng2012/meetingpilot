# Django 启动时就加载 Celery app，保证 @shared_task 装饰器能绑定到它
from .celery import app as celery_app

__all__ = ("celery_app",)
