from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import settings


def get_chat_model():
    # no real claude if mock mode or missing key
    if settings.use_mock_llm or not settings.anthropic_api_key:
        return None
    return ChatAnthropic(
        model=settings.anthropic_model,
        api_key=settings.anthropic_api_key,
        max_tokens=4096,
        temperature=0.2,
    )


def invoke_text(system: str, user: str) -> str:
    # one system + user turn; empty if no model
    llm = get_chat_model()
    if llm is None:
        return ""
    msg = llm.invoke(
        [
            SystemMessage(content=system),
            HumanMessage(content=user),
        ]
    )
    return getattr(msg, "content", str(msg)) or ""
