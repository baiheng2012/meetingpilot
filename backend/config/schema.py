"""
总 schema：把各个 app 的 Query / Mutation 合并成一个。
以后新增 app（比如 qa）时，只需在这里多继承一个类。
"""
import graphene

from meetings import schema as meetings_schema


class Query(meetings_schema.Query, graphene.ObjectType):
    pass


class Mutation(meetings_schema.Mutation, graphene.ObjectType):
    pass


schema = graphene.Schema(query=Query, mutation=Mutation)
