from langchain_groq import ChatGroq

from config import GROQ_API_KEY


class LLMService:

    @staticmethod
    def get_llm():

        return ChatGroq(
            api_key=GROQ_API_KEY,
            model="openai/gpt-oss-120b",
            temperature=0,
        )
