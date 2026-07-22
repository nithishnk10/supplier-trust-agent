from dotenv import load_dotenv
import os

# Load environment variables from .env
load_dotenv()

# API Keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


def validate_config():
    """Check if required environment variables are available."""
    missing = []

    if not GROQ_API_KEY:
        missing.append("GROQ_API_KEY")

    if not APIFY_API_TOKEN:
        missing.append("APIFY_API_TOKEN")

    return missing