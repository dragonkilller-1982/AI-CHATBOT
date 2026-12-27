from langchain_groq import ChatGroq

from config import GROQ_API_KEY, MODEL_NAME

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from .env")


llm = ChatGroq(
    model=MODEL_NAME,
    temperature=0,
    api_key=GROQ_API_KEY
)

