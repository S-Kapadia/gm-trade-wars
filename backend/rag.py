# Scouting report retrieval (RAG) for the rival GM agents.
import os
import time 
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from langchain.tools import tool  # with the other imports

DATA = Path(__file__).parent / "data"
SCOUTING_FILE = DATA / "scouting.txt"
INDEX_FILE = DATA / "scouting_index.json"

embeddings = GoogleGenerativeAIEmbeddings(model=os.getenv("EMBEDDINGS"))


def load_documents() -> list[Document]:
    docs = []
    for line in SCOUTING_FILE.read_text(encoding="utf-8").splitlines():
        if ":" not in line:
            continue
        name, report = line.split(":", 1)
        docs.append(Document(page_content=line.strip(), metadata={"player": name.strip()}))
    return docs


def get_store() -> InMemoryVectorStore:
    if INDEX_FILE.exists():
        return InMemoryVectorStore.load(str(INDEX_FILE), embedding=embeddings)

    docs = load_documents()
    store = InMemoryVectorStore(embedding=embeddings)
    batch_size = 90  # stay under the 100/min free-tier embedding limit
    for i in range(0, len(docs), batch_size):
        batch = docs[i : i + batch_size]
        store.add_documents(batch)
        print(f"Embedded {i + len(batch)}/{len(docs)}")
        if i + batch_size < len(docs):
            time.sleep(61)  # wait for the per-minute quota to reset
    store.dump(str(INDEX_FILE))
    return store


store = get_store()

retriever = store.as_retriever(search_kwargs={"k": 3})


@tool
def search_scouting_reports(query: str) -> str:
    """Search scouting reports by player name or by traits, e.g. 'Ivo Brennan'
    or 'young defenceman with high upside'. Returns the 3 most relevant reports."""
    docs = retriever.invoke(query)
    if not docs:
        return "No scouting reports found."
    return "\n".join(d.page_content for d in docs)

if __name__ == "__main__":
    print(search_scouting_reports.invoke({"query": "Ivo Brennan"}))