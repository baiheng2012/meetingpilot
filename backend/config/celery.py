"""
Celery 应用定义。
Celery 是"任务队列"：Django 把耗时工作（调用 Claude 要几秒到几十秒）丢给 Redis，
由独立的 worker 进程取出执行，这样 HTTP 请求能立刻返回，不会被 AI 调用阻塞。
"""
import os

from celery import Celery

# 告诉 Celery 使用哪个 Django 配置（worker 进程独立启动，需要自己指定）
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")

# 从 Django settings 中读取以 CELERY_ 开头的配置项（namespace 决定前缀）
app.config_from_object("django.conf:settings", namespace="CELERY")

# 自动扫描每个已安装 app 下的 tasks.py，注册其中的任务
app.autodiscover_tasks()
