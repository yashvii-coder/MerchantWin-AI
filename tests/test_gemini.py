
from agent.sales_agent import get_gemini_client


def main():
    client = get_gemini_client()
    print("Checking available Gemini models...\n")

    for model in client.models.list():
        if "generateContent" in (model.supported_actions or []):
            print(model.name)


if __name__ == "__main__":
    main()
