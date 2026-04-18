import boto3
import json
from typing import Any


def call_bedrock(model_id: str, payload: dict, step_name: str) -> Any | None:
    print(f"[Bedrock] Starting {step_name}...")
    print(f"[Bedrock] Using model: {model_id}")
    try:
        client = boto3.client("bedrock-runtime", region_name="us-east-1")
        response = client.invoke_model(
            modelId=model_id,
            body=json.dumps(payload),
        )
        print(f"[Bedrock] {step_name} succeeded.")
        return response
    except Exception as e:
        print(f"[Bedrock] {step_name} failed.")
        print(f"[Bedrock] Error: {e}")
        return None
