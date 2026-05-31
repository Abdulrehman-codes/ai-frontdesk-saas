"""
LangGraph ReAct agent.

Loop:
  user message
    → retrieve KB context
    → build prompt with context + history
    → LLM decides: answer directly OR call tool
    → execute tool(s)
    → final answer streamed back

Guardrails enforced in the system prompt:
  - Refuse out-of-KB answers
  - Never invent facts
  - Always cite retrieved chunks
"""
import json
import re
from datetime import datetime
from typing import AsyncIterator, Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models import Tenant
from app.providers.llm import get_llm_provider
from app.rag.retrieval import retrieve
from app.agent.prompts import SYSTEM_PROMPT
from app.agent import tools as tool_fns


async def run_agent_stream(
    tenant_id: UUID,
    conversation_id: UUID,
    history: list[dict],
    db: AsyncSession,
) -> AsyncIterator[dict]:
    # Load tenant config
    tenant_result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = tenant_result.scalar_one_or_none()
    business_name = tenant.name if tenant else "the business"
    vertical = tenant.vertical if tenant else "frontdesk"
    agent_cfg = tenant.agent_config_json if tenant else {}

    system = SYSTEM_PROMPT.format(
        business_name=business_name,
        vertical=vertical,
        current_datetime=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )

    # Get the latest user message
    user_message = history[-1]["content"] if history else ""

    # Step 1: Retrieve KB context
    chunks = await retrieve(query=user_message, tenant_id=tenant_id, db=db)
    context_block = ""
    if chunks:
        context_block = "\n\n---\nRetrieved knowledge base context:\n"
        for i, chunk in enumerate(chunks, 1):
            context_block += f"\n[{i}] {chunk.content[:600]}"
        context_block += "\n---\n"

    # Build messages for LLM
    messages = [{"role": "user", "content": system + context_block}]
    for msg in history[:-1]:
        messages.append(msg)
    messages.append({"role": "user", "content": user_message})

    llm = get_llm_provider(agent_cfg.get("llm_model"))

    # Step 2: Stream LLM response, detect tool calls
    full_text = []
    tool_call_buffer = []
    in_tool_call = False
    tool_json_buf = []

    async for token in llm.chat_stream(messages):
        # Detect inline JSON tool calls wrapped in <tool_call>...</tool_call>
        if "<tool_call>" in token:
            in_tool_call = True
        if in_tool_call:
            tool_json_buf.append(token)
            if "</tool_call>" in token:
                raw_json = "".join(tool_json_buf)
                raw_json = re.sub(r"</?tool_call>", "", raw_json).strip()
                try:
                    call = json.loads(raw_json)
                    result = await _dispatch_tool(call, tenant_id, conversation_id, db)
                    tool_call_buffer.append({"call": call, "result": result})
                    yield {"type": "tool_call", "content": {"call": call, "result": result}}

                    # Continue with tool result appended
                    tool_result_msg = f"\n[Tool result for {call.get('tool')}]: {json.dumps(result)}\n"
                    full_text.append(tool_result_msg)
                    yield {"type": "token", "content": tool_result_msg}
                except Exception:
                    pass
                tool_json_buf = []
                in_tool_call = False
        else:
            full_text.append(token)
            yield {"type": "token", "content": token}

    yield {"type": "done", "content": "".join(full_text)}


async def _dispatch_tool(
    call: dict,
    tenant_id: UUID,
    conversation_id: UUID,
    db: AsyncSession,
) -> Any:
    tool_name = call.get("tool", "")
    args = call.get("args", {})

    if tool_name == "search_kb":
        return await tool_fns.search_kb(
            query=args.get("query", ""),
            tenant_id=tenant_id,
            db=db,
        )
    elif tool_name == "check_availability":
        return await tool_fns.check_availability(
            date_str=args.get("date", ""),
            tenant_id=tenant_id,
            db=db,
        )
    elif tool_name == "book_appointment":
        return await tool_fns.book_appointment(
            slot_start=args.get("slot_start", ""),
            slot_end=args.get("slot_end", ""),
            lead_id=args.get("lead_id"),
            tenant_id=tenant_id,
            db=db,
        )
    elif tool_name == "capture_lead":
        return await tool_fns.capture_lead(
            fields=args.get("fields", {}),
            conversation_id=str(conversation_id),
            tenant_id=tenant_id,
            db=db,
        )
    elif tool_name == "escalate":
        return await tool_fns.escalate(
            reason=args.get("reason", ""),
            conversation_id=str(conversation_id),
            tenant_id=tenant_id,
            db=db,
        )
    else:
        return {"error": f"Unknown tool: {tool_name}"}
