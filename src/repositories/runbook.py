
from pgvector.sqlalchemy  import Vector
from sqlalchemy import bindparam, delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.runbook import RunbookChunks

class RunbookRepository:

    def __init__(self,session:AsyncSession):
        self.session=session


    async def clear_all(self)-> None:
        await self.session.execute(delete(RunbookChunks))

    async def add_chunks(self, chunks: list[RunbookChunks])->None:
        self.session.add_all(chunks)
        await self.session.flush()

    async def hybrid_search(self, query:str, query_embedding:list[float], limit: int=3)-> list[tuple[str,str]]:
        sql = text("""
            WITH semantic AS (
                SELECT
                    id,
                    ROW_NUMBER() OVER (ORDER BY embedding <=> :query_embedding) AS rank
                FROM runbook_chunks
                ORDER BY embedding <=> :query_embedding
                LIMIT 10
            ),
            keyword AS (
                SELECT
                    id,
                    ROW_NUMBER() OVER (
                        ORDER BY ts_rank_cd(to_tsvector('simple', content), plainto_tsquery('simple', :query)) DESC
                    ) AS rank
                FROM runbook_chunks
                WHERE to_tsvector('simple', content) @@ plainto_tsquery('simple', :query)
                LIMIT 10
            )
            SELECT
                rc.source,
                rc.content,
                COALESCE(1.0 / (60 + s.rank), 0.0) + COALESCE(1.0 / (60 + k.rank), 0.0) AS rrf_score
            FROM runbook_chunks rc
            LEFT JOIN semantic s ON rc.id = s.id
            LEFT JOIN keyword k ON rc.id = k.id
            WHERE s.id IS NOT NULL OR k.id IS NOT NULL
            ORDER BY rrf_score DESC
            LIMIT :limit;
        """).bindparams(bindparam("query_embedding", type_=Vector(3072)))

        result = await self.session.execute(sql, {"query": query, "query_embedding": query_embedding, "limit": limit})

        return [(row.source, row.content) for row in result.all()]