from typing import List, Dict

class ConversationMemory:
    """
    Stores a rolling history of (question, answer) pairs per session.
    Caps history at a configurable limit to fit in context windows.
    """
    def __init__(self, max_exchanges: int = 5):
        self.max_exchanges = max_exchanges
        self.history: List[Dict[str, str]] = []

    def add_exchange(self, user_question: str, assistant_answer: str):
        self.history.append({"role": "user", "content": user_question})
        self.history.append({"role": "assistant", "content": assistant_answer})
        
        # Enforce max exchanges (2 messages per exchange)
        if len(self.history) > self.max_exchanges * 2:
            self.history = self.history[-(self.max_exchanges * 2):]

    def get_context(self) -> List[Dict[str, str]]:
        """Returns the message history in OpenAI/Groq format"""
        return self.history
        
    def clear(self):
        self.history = []
