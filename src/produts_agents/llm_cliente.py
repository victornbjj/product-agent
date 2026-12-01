import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


url = os.environ["LLM_BASE_URL"]
api_key= os.environ["LLM_API_KEY"]
model= os.environ["LLM_MODEL"]

cliente = OpenAI(
    base_url=url,
    api_key=api_key,  
    timeout=30,
    max_retries=3
)

