from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_community.retrievers import BM25Retriever
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
import time

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

embedding_model = GoogleGenerativeAIEmbeddings(model="gemini-embedding-2")

docs = PyPDFDirectoryLoader("company_policies").load()

splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
chunks = splitter.split_documents(docs)

vector_store = Chroma(
    collection_name="shopease_policies",
    embedding_function=embedding_model,
    persist_directory="./chroma_db"
)

if vector_store._collection.count() < len(chunks):
    for start in range(0, len(chunks), 80):
        vector_store.add_documents(
            chunks[start:start + 80],
            ids=[str(i) for i in range(start, min(start + 80, len(chunks)))]
        )
        time.sleep(65)

bm25_retriever = BM25Retriever.from_documents(chunks)
bm25_retriever.k = 5

hybrid_retriever = EnsembleRetriever(
    retrievers=[bm25_retriever, vector_store.as_retriever(search_kwargs={"k": 5})],
    weights=[0.2, 0.8]
)
