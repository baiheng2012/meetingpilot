from django.db import migrations
from pgvector.django import VectorExtension


class Migration(migrations.Migration):
    """在 Postgres 中执行 CREATE EXTENSION vector（阶段4的向量字段依赖它）。"""

    dependencies = []

    operations = [
        VectorExtension(),
    ]
