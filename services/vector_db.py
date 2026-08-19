import os
import chromadb
from chromadb.config import Settings
from langchain_huggingface import HuggingFaceEmbeddings

# Initialize the embedding model globally so it's only loaded once
print("Initializing embedding model (this may take a moment)...")
embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
print("Embedding model loaded.")

# Initialize ChromaDB locally
CHROMA_PERSIST_DIR = os.path.join(os.path.dirname(__file__), "..", "chroma_db")
chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)

# Get or create the policy collection
policy_collection = chroma_client.get_or_create_collection(name="company_policies")

def add_policy_to_vector_db(policy_id: str, text: str):
    """
    Adds a text policy to the vector database.
    """
    # Generate embeddings via LangChain
    embeddings = embedding_model.embed_documents([text])
    
    policy_collection.upsert(
        ids=[policy_id],
        embeddings=embeddings,
        documents=[text],
        metadatas=[{"type": "unstructured_policy"}]
    )

def search_policies(query: str, n_results: int = 3):
    """
    Searches the vector database for policies relevant to the query.
    """
    query_embedding = embedding_model.embed_query(query)
    
    results = policy_collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    
    # Results['documents'] is a list of lists.
    if results and results['documents'] and len(results['documents'][0]) > 0:
        return results['documents'][0]
    return []
