"""Simple command-line smoke test for the local Ollama model."""
import ollama

if __name__ == "__main__":
    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[{"role": "user", "content": "Say hello in one sentence."}]
    )
    print(response["message"]["content"])
