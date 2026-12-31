import os
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import ValidationError
from schema import ArchitectureProject
from vector_search import search_knowledge_base

load_dotenv()


def get_client():
    return OpenAI(api_key=os.getenv("OPENAI_API_KEY"), base_url=os.getenv("BASE_URL"))


def ask_model(messages):
    """Ask the model and return raw JSON response."""
    client = get_client()
    reply = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=messages,
        response_format={"type": "json_object"},
    )
    return reply.choices[0].message.content


def read_project(text):
    """Extract architecture project data from text using RAG."""
    # Load system prompt (persona)
    with open("prompt.txt", encoding="utf-8") as file:
        prompt = file.read()

    # RAG search
    context = search_knowledge_base(text)
    
    final_prompt = f"{prompt}\n\nRelevant Project Knowledge:\n{context}"

    messages = [
        {"role": "system", "content": final_prompt},
        {"role": "user", "content": text},
    ]

    answer = ask_model(messages)
    try:
        return ArchitectureProject.model_validate_json(answer)
    except ValidationError as error:
        # Retry with error feedback
        messages.append({"role": "assistant", "content": answer})
        messages.append({
            "role": "user",
            "content": f"Fix this validation error and reply with JSON only: {error}"
        })
        answer = ask_model(messages)
        return ArchitectureProject.model_validate_json(answer)


def extract_project_data(text: str) -> dict:
    """Extract project data and return as dictionary."""
    project = read_project(text)
    return {
        "title": project.title,
        "location": project.location,
        "architect": project.architect,
        "description": project.description,
        "key_features": project.key_features,
        "project_type": project.project_type
    }
