import json
import os
from typing import Dict, Generator, List, Tuple

from dotenv import load_dotenv
from openai import OpenAI

from tools import AVAILABLE_FUNCTIONS, TOOLS_SCHEMA
from rag_engine import retrieve_context

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = """Bạn là AI Assistant của một website doanh nghiệp.

Quy tắc:
1. Trả lời bằng tiếng Việt, rõ ràng và hữu ích.
2. Khi cần tính toán, hãy dùng calculator tool.
3. Khi user hỏi thời tiết, hãy dùng weather tool.
4. Với câu hỏi về tài liệu nội bộ, ưu tiên Context từ RAG.
5. Không bịa thông tin nội bộ. Nếu Context không có dữ liệu cần thiết,
   hãy nói rõ rằng bạn không tìm thấy thông tin trong tài liệu.
6. Context của trang web chỉ là bối cảnh, không phải nguồn sự thật tuyệt đối.
"""


# Simple in-memory conversation memory for the workshop demo.
MEMORY: Dict[str, List[dict]] = {}
MAX_MEMORY_MESSAGES = 10


def get_memory(session_id: str) -> List[dict]:
    return MEMORY.setdefault(session_id, [])


def add_memory(session_id: str, message: dict) -> None:
    memory = get_memory(session_id)
    memory.append(message)
    if len(memory) > MAX_MEMORY_MESSAGES:
        del memory[:-MAX_MEMORY_MESSAGES]


def build_messages(
    session_id: str,
    user_message: str,
    page_context: dict | None = None,
) -> List[dict]:
    context_chunks = retrieve_context(user_message, top_k=3)

    rag_context = "\n\n".join(context_chunks)
    page_context = page_context or {}

    system = SYSTEM_PROMPT
    if rag_context:
        system += (
            "\n\n=== RAG CONTEXT ===\n"
            + rag_context
            + "\n=== END RAG CONTEXT ==="
        )

    if page_context:
        system += (
            "\n\n=== PAGE CONTEXT ===\n"
            f"URL: {page_context.get('url', '')}\n"
            f"Title: {page_context.get('title', '')}\n"
            "=== END PAGE CONTEXT ==="
        )

    messages = [{"role": "system", "content": system}]
    messages.extend(get_memory(session_id))
    messages.append({"role": "user", "content": user_message})
    return messages


def _execute_tool_calls(message) -> Tuple[List[dict], List[str]]:
    """Execute tool calls and return tool messages + human-readable badges."""
    tool_messages = []
    badges = []

    for tool_call in message.tool_calls or []:
        name = tool_call.function.name
        raw_args = tool_call.function.arguments or "{}"

        try:
            args = json.loads(raw_args)
        except json.JSONDecodeError:
            args = {}

        function = AVAILABLE_FUNCTIONS.get(name)
        if function is None:
            result = f"Tool không tồn tại: {name}"
        else:
            result = function(**args)

        tool_messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            }
        )
        badges.append(name)

    return tool_messages, badges


def stream_chat(
    session_id: str,
    user_message: str,
    page_context: dict | None = None,
) -> Generator[tuple[str, str], None, None]:
    """
    Yields:
      ("tool", tool_name) for tool badges
      ("text_delta", text_piece) for final answer
    """
    messages = build_messages(session_id, user_message, page_context)

    # First pass: let the model decide whether a tool is needed.
    first = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS_SCHEMA,
        tool_choice="auto",
    )

    assistant_message = first.choices[0].message

    if assistant_message.tool_calls:
        messages.append(assistant_message.model_dump(exclude_none=True))

        tool_messages, badges = _execute_tool_calls(assistant_message)
        for badge in badges:
            yield ("tool", badge)

        messages.extend(tool_messages)

        # Second pass streams the final natural-language answer.
        stream = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            stream=True,
        )
    else:
        stream = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            stream=True,
        )

    full_text = ""
    for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
            full_text += delta
            yield ("text_delta", delta)

    add_memory(session_id, {"role": "user", "content": user_message})
    add_memory(session_id, {"role": "assistant", "content": full_text})
