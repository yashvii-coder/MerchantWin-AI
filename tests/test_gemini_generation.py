
from agent.sales_agent import MODEL_NAME, get_gemini_client


def main():
    client = get_gemini_client()
    print(f"Testing configured Gemini model: {MODEL_NAME}")

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents="Reply with: MerchantWin AI is working."
    )
    print("Gemini returned a response.")


if __name__ == "__main__":
    main()
