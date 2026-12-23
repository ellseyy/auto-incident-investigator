


import asyncio
from pathlib import Path


from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import text


from src.repositories.runbook import RunbookRepository
from src.core.config import settings
from src.core.database import async_session
from src.models.runbook import RunbookChunks


DATA_DIR=Path("data/docs")

async def ingest()->None:
    splitter=RecursiveCharacterTextSplitter(chunk_size=500,chunk_overlap=50)
    embeddings=GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=settings.google_api_key
        )

    all_text=[]
    all_meta=[]

    

    for md_file in DATA_DIR.glob("*.md"):
        text = md_file.read_text(encoding="utf-8")
        chunks=splitter.split_text(text)

        for idx,chunk in enumerate(chunks):
            all_text.append(chunk)
            all_meta.append((md_file.name, idx, chunk))

    if not all_text:
        return


    vectors = await embeddings.aembed_documents(all_text)

    chunk_models = []
    for (source, idx, content), vec in zip(all_meta, vectors):
        chunk_model = RunbookChunks(
                source=source,
                chunk_index=idx,
                content=content,
                embedding=vec
        )
        chunk_models.append(chunk_model)

    async with async_session() as session:
        repo=RunbookRepository(session)
        await repo.clear_all()
        await repo.add_chunks(chunk_models)
        await session.commit()
        print(f"Indexed {len(chunk_models)} chunks.")


if __name__ == "__main__":
    asyncio.run(ingest())