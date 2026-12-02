"""Streaming client for any OpenAI-compatible chat endpoint."""
import json
import re

import requests

from .config import settings

LENGTHS = {
    "short": "Keep it brief: 4-6 lines, the key points only.",
    "medium": "Aim for about 150-250 words.",
    "long": "Give a detailed, well-structured answer of about 400-600 words with headings.",
}

SYSTEM = (
    "You are a precise assistant that answers questions from a private document collection. "
    "Answer ONLY using the numbered sources provided. "
    "Write a clear, well-organised answer; use Markdown headings, bullet points and tables where they help. "
    "Cite the sources you used inline as [1], [2] ... using ONLY the numbers 1 to {n} that appear before each source. "
    "Never invent other reference numbers, even if the sources themselves contain bracketed numbers. "
    "If the sources do not contain the answer, say so plainly and do not make things up."
)


def build_messages(question, hits, length="medium", history=None, image_data_url=None, image_text=""):
    ctx = "\n\n".join(
        f"[{i + 1}] ({c['collection']}{' / ' + c['folder'] if c.get('folder') else ''} | {c['file'].split('/')[-1]}, p{c.get('page', 1)})\n{c['text']}"
        for i, (c, _) in enumerate(hits)
    ) or "(no matching sources)"
    user = f"Sources:\n{ctx}\n\n"
    if image_text:
        user += f"Text read from the attached image:\n{image_text}\n\n"
    user += f"Question: {question or 'Answer the question shown in the image.'}\n\n{LENGTHS.get(length, LENGTHS['medium'])}"
    system = SYSTEM.format(n=max(1, len(hits)))
    if settings.system_prompt:
        system += "\n\nAdditional instructions:\n" + settings.system_prompt
    msgs = [{"role": "system", "content": system}]
    for turn in (history or [])[-4:]:
        if turn.get("role") in ("user", "assistant") and turn.get("content"):
            msgs.append({"role": turn["role"], "content": str(turn["content"])[:2000]})
    if image_data_url and settings.llm_vision:
        msgs.append({"role": "user", "content": [{"type": "text", "text": user},
                                                 {"type": "image_url", "image_url": {"url": image_data_url}}]})
    else:
        msgs.append({"role": "user", "content": user})
    return msgs


_THINK = re.compile(r"<think>.*?(</think>|$)", re.S)


def stream_chat(messages):
    """Yield text deltas. Hides <think>...</think> reasoning blocks some models emit."""
    body = {"model": settings.llm_model, "messages": messages, "stream": True,
            "max_tokens": settings.llm_max_tokens, "temperature": settings.llm_temperature}
    body.update(settings.llm_extra_body)
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
    raw, shown = "", 0
    # (connect, read) timeout: read timeout applies between streamed chunks, not the whole answer.
    with requests.post(settings.llm_base_url + "/chat/completions", json=body, headers=headers,
                       stream=True, timeout=(15, 180)) as r:
        if r.status_code >= 400:
            raise RuntimeError(f"LLM returned HTTP {r.status_code}: {r.text[:300]}")
        for line in r.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                delta = json.loads(data)["choices"][0]["delta"].get("content") or ""
            except (KeyError, IndexError, json.JSONDecodeError):
                continue
            raw += delta
            visible = _THINK.sub("", raw).lstrip()
            if len(visible) > shown:
                yield visible[shown:]
                shown = len(visible)


def ping():
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
    try:
        r = requests.get(settings.llm_base_url + "/models", headers=headers, timeout=6)
        return r.ok, (None if r.ok else f"HTTP {r.status_code}")
    except requests.RequestException as e:
        return False, type(e).__name__
