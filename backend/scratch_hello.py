"""Smoke test: checks .env loading, the model API key, and LangSmith tracing.
Run manually: python scratch_hello.py. Makes one real model call."""

import os

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.tracers.langchain import wait_for_all_tracers

load_dotenv()

print("LANGSMITH_TRACING:", os.getenv("LANGSMITH_TRACING"))
print("LANGSMITH_PROJECT:", os.getenv("LANGSMITH_PROJECT"))
print("MODEL:", os.getenv("MODEL"))

model = init_chat_model(os.getenv("MODEL"))
response = model.invoke("Say hi like a grumpy hockey GM.")
print(response)

wait_for_all_tracers()
