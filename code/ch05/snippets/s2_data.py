import json

text = """{
  "choices": [
    {"message": {"role": "assistant", "content": "Hot"}, "finish_reason": "stop"}
  ],
  "usage": {"prompt_tokens": 12, "completion_tokens": 1}
}"""

response = json.loads(text)
print(type(response).__name__, type(response["choices"]).__name__)

first = response["choices"][0]
print(first["message"]["content"])
print(len(response["choices"]))
print(response["usage"].get("cached_tokens", 0))
