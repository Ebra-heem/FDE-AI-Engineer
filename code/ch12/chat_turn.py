"""One turn of a conversation: load, answer, save, and shorten when needed."""
import assistant  # Chapter 11
from history import last_turns
from memory import Memory, compact
from stores import Sessions, Transcript


def handle(client, summariser, model: str, toolbox, sessions: Sessions,
           transcript: Transcript, conversation_id: str, question: str) -> str:
    """Answer one question. toolbox.customer_id comes from the login session."""
    customer_id = toolbox.customer_id
    lock = sessions.lock(customer_id, conversation_id)  # raises Busy
    try:
        memory = sessions.load(customer_id, conversation_id)
        if memory is None:  # new, or expired: rebuild from the permanent copy
            old = transcript.load(customer_id, conversation_id)
            memory = Memory(messages=last_turns(old, 10) if old else [])
        user = {"role": "user", "content": question}
        memory.messages.append(user)
        prompt = memory.prompt(assistant.SYSTEM)
        size = len(prompt)
        answer = assistant.ask(client, model, toolbox, prompt)
        if answer.stopped_by == "done":
            new = [user] + prompt[size:]
        else:  # an unfinished tool chain must not enter the history
            new = [user, {"role": "assistant", "content": answer.text}]
        transcript.append(customer_id, conversation_id, new)
        memory.messages[-1:] = new
        compact(summariser, memory)
        sessions.save(customer_id, conversation_id, memory)
        return answer.text
    finally:
        lock.release()
