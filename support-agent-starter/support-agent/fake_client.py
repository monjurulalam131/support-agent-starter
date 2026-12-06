"""A fake LLM client so you can test the code without an API key."""
from types import SimpleNamespace


def make_response(content=None, tool_calls=None):
    calls = None
    if tool_calls:
        calls = [SimpleNamespace(id=f"call_{i}", function=SimpleNamespace(name=n, arguments=a))
                 for i, (n, a) in enumerate(tool_calls)]
    msg = SimpleNamespace(content=content, tool_calls=calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=msg)],
                           usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5))


class FakeClient:
    """Returns scripted responses in order; if the script runs out, replies with fixed text."""
    def __init__(self, scripted=None, default_text="Hello! How can I help you?"):
        self.scripted = list(scripted or [])
        self.default_text = default_text
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        if self.scripted:
            return self.scripted.pop(0)
        return make_response(self.default_text)
