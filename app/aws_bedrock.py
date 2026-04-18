import json
import boto3
from typing import Any

_MODEL_ID = "amazon.nova-lite-v1:0"


def invoke(prompt: str, step_name: str, system: str | None = None, max_tokens: int = 1024) -> str | None:
    """
    Call Bedrock Amazon Nova Lite and return the text response, or None on failure.
    """
    print(f"[AWS:Bedrock] Starting {step_name}...")
    print(f"[AWS:Bedrock] Model: {_MODEL_ID}")

    payload: dict[str, Any] = {
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
        "inferenceConfig": {
            "maxTokens": max_tokens,
            "temperature": 0.0,
            "topP": 1.0,
        },
    }
    if system:
        payload["system"] = [{"text": system}]

    try:
        client = boto3.client("bedrock-runtime", region_name="us-east-1")
        response = client.invoke_model(modelId=_MODEL_ID, body=json.dumps(payload))
        raw = json.loads(response["body"].read())
        text = raw["output"]["message"]["content"][0]["text"]
        print(f"[AWS:Bedrock] {step_name} succeeded.")
        return text
    except Exception as e:
        print(f"[AWS:Bedrock] {step_name} failed.")
        print(f"[AWS:Bedrock] Error: {e}")
        return None
