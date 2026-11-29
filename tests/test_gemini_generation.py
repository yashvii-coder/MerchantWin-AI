
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

models = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.6-flash"
]

for model in models:

    print(f"\nTesting model: {model}")

    try:

        response = client.models.generate_content(
            model=model,
            contents="Reply with: MerchantWin AI is working."
        )

        print("SUCCESS:", response.text)
        print("Working model:", model)
        break

    except Exception as error:

        print("FAILED")
        print("Code:", getattr(error, "code", None))
        print("Message:", getattr(error, "message", str(error)))
