from django.contrib import admin
from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from graphene_django.views import GraphQLView

urlpatterns = [
    path("admin/", admin.site.urls),
    # graphiql=True 提供浏览器内的 GraphQL 调试界面。
    # csrf_exempt：开发期方便前端直接调用；上线前需改为正确的认证/CSRF 方案（写进 README 的 TODO）。
    path("graphql/", csrf_exempt(GraphQLView.as_view(graphiql=True))),
]
