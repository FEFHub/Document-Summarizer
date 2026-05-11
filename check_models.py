import os
from google import genai
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

print("Here are ALL the models your API key can access:")
print("-" * 40)

for model in client.models.list():
    print(model.name)