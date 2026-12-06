import config
from openai import OpenAI
c = OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL, timeout=30, max_retries=0)
try:
    r = c.chat.completions.create(model=config.MODEL, messages=[{"role": "user", "content": "Say hi"}])
    print("OK:", config.MODEL, "->", r.choices[0].message.content)
except Exception as e:
    print("FAIL:", config.MODEL, type(e).__name__)
