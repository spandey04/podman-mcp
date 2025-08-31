import asyncio
import json
import os
import requests
from fastmcp import Client
from fastmcp.exceptions import ToolError

# ----------------------------
# Safety configuration
# ----------------------------
ALLOWED_IMAGES = ["nginx", "redis", "alpine"]  # Only allow trusted images
ALLOW_MUTATIONS = os.getenv("ALLOW_MUTATIONS", "false").lower() == "true"

# Prefer env var, fallback to a hardcoded test key
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# ----------------------------
# LLM configuration
# ----------------------------

LLM_MODEL = "openai/gpt-3.5-turbo"
SYSTEM_PROMPT = """
You are a Podman orchestration assistant.
You do NOT explain commands or give natural language responses.
You ONLY return valid JSON objects describing tool calls.

Available tools:
- podman_list_containers(all: bool)
- podman_run(image: str, name: str)
- podman_stop(container_id: str)
- podman_remove(container_id: str)
- podman_logs(container_id: str, tail: int = 100)

Return format (strict JSON, no markdown, no text outside JSON):
{
  "tool": "tool_name",
  "args": { ... }
}
"""


async def query_llm(user_prompt: str) -> dict:
    """
    Calls the OpenRouter API and enforces strict JSON parsing.
    Retries once if invalid JSON is returned.
    """
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    def ask(prompt: str):
        payload = {
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ]
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=30)
        data = resp.json()
        return data.get("choices", [{}])[0].get("message", {}).get("content", "")

    raw = ask(user_prompt)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        print(" Invalid JSON, retrying...")
        raw = ask(user_prompt)
        try:
            return json.loads(raw)
        except Exception:
            raise ValueError(f" LLM returned invalid JSON:\n{raw}")


# ----------------------------
# Conversational orchestration
# ----------------------------
async def run_conversation():
    async with Client("podman_mcp.py") as client:
        print("=== Podman LLM Agent ===")
        print("Type 'exit' to quit.\n")

        while True:
            user_input = input("You: ").strip()
            if user_input.lower() in ("exit", "quit"):
                break

            try:
                llm_call = await query_llm(user_input)
                tool_name = llm_call.get("tool")
                args = llm_call.get("args", {})

                #  Safety checks
                if tool_name == "podman_run" and args.get("image") not in ALLOWED_IMAGES:
                    print(f" Image '{args.get('image')}' not allowed by policy.")
                    continue

                if tool_name in ("podman_run", "podman_stop", "podman_remove") and not ALLOW_MUTATIONS:
                    print(" Mutations are disabled. Set ALLOW_MUTATIONS=true to allow.")
                    continue

                #  Execute tool
                result = await client.call_tool(tool_name, args)
                print("Agent:", result.data)

            except ToolError as e:
                print(f" ToolError: {e}")
            except Exception as e:
                print("Error:", e)


if __name__ == "__main__":
    asyncio.run(run_conversation())
