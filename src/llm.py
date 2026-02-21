import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

class ModelProvider:
    """
    Centralized provider to switch between Gemini and OpenAI.
    """
    def __init__(self, provider: str = "google", model_name: Optional[str] = None):
        self.provider = provider.lower()
        
        # Set defaults based on provider if model_name isn't specified
        if self.provider == "google":
            self.model_name = model_name or "gemini-3-flash-preview"
            self.api_key = os.getenv("GOOGLE_API_KEY")
        elif self.provider == "openai":
            self.model_name = model_name or "gpt-4o-mini"
            self.api_key = os.getenv("OPENAI_API_KEY")
        else:
            raise ValueError("Provider must be 'google' or 'openai'")

        if not self.api_key:
            raise ValueError(f"API Key for {self.provider} not found in environment.")

    def get_model(self, temperature: float = 0):
        if self.provider == "google":
            return ChatGoogleGenerativeAI(
                model=self.model_name,
                google_api_key=self.api_key,
                temperature=temperature,
                convert_system_message_to_human=True 
            )
        else:
            return ChatOpenAI(
                model=self.model_name,
                api_key=self.api_key,
                temperature=temperature
            )