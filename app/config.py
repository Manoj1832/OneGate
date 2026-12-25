import os
from dotenv import load_dotenv
import litellm
from litellm import Router

load_dotenv()
litellm.drop_params = True

def dep(alias, env):
    return {
        "model_name": alias,
        "litellm_params": {"model": os.environ[env]},
    }

router = Router(
    model_list=[
        dep("chat", "GROQ_MODEL"),
        dep("chat-backup", "GEMINI_MODEL"),
        dep("chat-last", "OPENAI_MODEL"),
    ],
    fallbacks=[{"chat": ["chat-backup", "chat-last"]}],
)