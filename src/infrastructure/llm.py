"""LLM infrastructure - Ollama integration via LangChain."""

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import Settings

settings = Settings()


def get_llm():
    """Create ChatOllama instance."""
    return ChatOllama(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        temperature=0.3,
    )


async def generate_insight(prompt: str, context: str = "") -> str:
    """Generate insight using local LLM."""
    llm = get_llm()
    system = (
        "Você é um assistente especializado em TI. "
        "Forneça respostas concisas e acionáveis."
    )
    messages = [
        SystemMessage(content=system),
        HumanMessage(content=f"Contexto:\n{context}\n\nPergunta: {prompt}"),
    ]
    response = await llm.ainvoke(messages)
    return response.content
