"""Ask one question by hand, the way a demo does.

Usage: python ask.py v1 "How many credits do I need to graduate?"
"""

import sys

from llm_client import LLMClient
from run_eval import system_prompt

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    client = LLMClient(timeout=120)
    print(client.ask(sys.argv[2], system=system_prompt(sys.argv[1])).text)
