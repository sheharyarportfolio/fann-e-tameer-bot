import os
import json
import numpy as np
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

def get_client():
    return OpenAI(api_key=os.getenv("OPENAI_API_KEY"), base_url=os.getenv("BASE_URL"))

def get_embedding(text, model="text-embedding-3-small"):
    client = get_client()
    text = text.replace("\n", " ")
    response = client.embeddings.create(input=[text], model=model)
    return response.data[0].embedding

def cosine_similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def search_knowledge_base(query, k=3):
    """Search the knowledge base using cosine similarity."""
    with open("knowledge_base.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    
    query_embedding = get_embedding(query)
    
    # Calculate similarities
    for item in data:
        item["similarity"] = cosine_similarity(query_embedding, item["embedding"])
    
    # Sort by similarity and return top k
    sorted_data = sorted(data, key=lambda x: x["similarity"], reverse=True)[:k]
    
    return "\n\n".join([item["content"] for item in sorted_data])