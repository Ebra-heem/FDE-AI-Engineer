"""The same request through Chat Completions and through Responses."""
import os

from openai import OpenAI

client = OpenAI(timeout=30)
model = os.environ["MODEL"]
rules = "Answer in one short sentence."
question = "What is a refund?"

chat = client.chat.completions.create(
    model=model,
    messages=[
        {"role": "system", "content": rules},
        {"role": "user", "content": question},
    ],
    max_completion_tokens=2000,
)
print("chat     :", chat.choices[0].message.content)
print("  tokens :", chat.usage.prompt_tokens, chat.usage.completion_tokens)

response = client.responses.create(
    model=model,
    instructions=rules,
    input=question,
    max_output_tokens=2000,
    store=False,  # do not keep this response on the provider's side
)
print("responses:", response.output_text)
print("  tokens :", response.usage.input_tokens, response.usage.output_tokens)
