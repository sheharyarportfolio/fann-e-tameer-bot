import os
import json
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

# Data to index - architecture projects
data = [
    {
        "id": "D117",
        "content": "D117 is a private residence organized around courtyards, using layered volumes, brick materiality, and landscape integration to create a fluid, contextual, and experiential domestic architecture. Architect: Fawad Suhail"
    },
    {
        "id": "Solid_to_Void",
        "content": "From Solid to Void blends classical elegance with timeless materials like Travertine and Indian Green stone, creating a refined, enduring home with modern design sensibilities. Architect: Alvie & Rao Architects Syndicate"
    },
    {
        "id": "Air_BnB",
        "content": "A bold, three-story residence by ARSYN blending modern aesthetics, dynamic functionality, and flexible design, the design offers charm, privacy, and long-term adaptability. Architect: Alvie & Rao Architects Syndicate"
    },
    {
        "id": "The_Last_Tribe",
        "content": "Inspired by the Himalayas, The Last Tribe features organic, cave-like spaces with soft, ambient lighting and a central courtyard, creating an immersive and culturally rooted dining experience. Architect: Alvie & Rao Architects Syndicate"
    },
    {
        "id": "Rare",
        "content": "Rare's design seamlessly fuses tradition and innovation, with every detail—from facade to interior—reflecting the restaurant's unique brand identity. Architect: Alvie & Rao Architects Syndicate"
    }
]

def build_index():
    print("Generating embeddings for knowledge base...")
    indexed_data = []
    for item in data:
        embedding = get_embedding(item["content"])
        indexed_data.append({
            "id": item["id"],
            "content": item["content"],
            "embedding": embedding
        })
    
    with open("knowledge_base.json", "w", encoding="utf-8") as f:
        json.dump(indexed_data, f, indent=2)
    print("Knowledge base created successfully (knowledge_base.json)!")

if __name__ == "__main__":
    build_index()