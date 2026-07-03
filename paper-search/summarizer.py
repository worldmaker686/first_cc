import json
import os
import time

import requests


def _call_llm_with_error(base_url: str, api_key: str, model: str, messages: list[dict], timeout: int = 60):
    """Call an OpenAI-compatible endpoint and return (content, error).

    error is None on success.
    """
    if not base_url or not api_key or not model:
        return "", "LLM 参数不完整（缺少 base_url / api_key / model）"
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 1,
        "max_tokens": 512,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "Connection": "close",
    }
    for attempt in range(3):
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=timeout)
            print(f"[Summarizer] HTTP status: {resp.status_code}")
            if resp.status_code != 200:
                body_preview = resp.text[:500]
                print(f"[Summarizer] Response body: {body_preview}")
            resp.raise_for_status()
            result = resp.json()
            msg = result["choices"][0]["message"]
            content = msg.get("content", "")
            if not content and attempt < 2:
                print(f"[Summarizer] LLM returned empty, retrying in 5s... (attempt {attempt + 1}/3)")
                time.sleep(5)
                continue
            print(f"[Summarizer] LLM ok, content length={len(content)}")
            return content.strip(), None
        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response else 0
            if status == 429 and attempt < 2:
                wait = 10 * (attempt + 1)
                print(f"[Summarizer] Hit 429 rate limit, waiting {wait}s before retry... (attempt {attempt + 1}/3)")
                time.sleep(wait)
                continue
            err_msg = f"LLM call failed: {e}"
            print(f"[Summarizer] {err_msg}")
            return "", err_msg
        except Exception as e:
            err_msg = f"LLM call failed: {e}"
            print(f"[Summarizer] {err_msg}")
            return "", err_msg
    return "", "LLM 连续 3 次返回空内容"


def _call_llm(base_url: str, api_key: str, model: str, messages: list[dict], timeout: int = 60) -> str:
    """Backwards-compatible wrapper that returns content or empty string on error."""
    content, _ = _call_llm_with_error(base_url, api_key, model, messages, timeout)
    return content


def summarize_paper(title: str, abstract: str, llm_config: dict, mode: str = "llm", scope: str = "both") -> dict[str, str]:
    """Generate bilingual summaries for a paper.

    Returns {"en": "...", "zh": "..."}.
    """
    result = {"en": "", "zh": ""}
    if mode == "none":
        return result

    base_url = llm_config.get("base_url", "")
    api_key = llm_config.get("api_key", "")
    if not api_key:
        api_key = os.environ.get(llm_config.get("api_key_env", "LLM_API_KEY"), "")
    model = llm_config.get("model", "")
    system_prompts = llm_config.get("system_prompts", {})

    if not base_url or not api_key or not model:
        print("[Summarizer] LLM not configured, skipping summarization.")
        return result

    # Heuristic mode: naive truncation / keyword extraction
    if mode == "heuristic":
        text = f"{title}. {abstract}"
        result["en"] = text[:300] + ("..." if len(text) > 300 else "")
        result["zh"] = result["en"]
        return result

    # LLM mode
    max_abstract_len = 4000
    if len(abstract) > max_abstract_len:
        abstract = abstract[:max_abstract_len] + "..."

    user_text = f"Title: {title}\nAbstract: {abstract}"

    if scope in ("tldr", "both"):
        en_summary = _call_llm(
            base_url, api_key, model,
            [
                {"role": "user", "content": f"{system_prompts.get('en', 'Summarize in English concisely.')}\n\n{user_text}"},
            ]
        )
        time.sleep(1.5)
        zh_summary = _call_llm(
            base_url, api_key, model,
            [
                {"role": "user", "content": f"{system_prompts.get('zh', '请用中文简要总结。')}\n\n{user_text}"},
            ]
        )
        result["en"] = en_summary
        result["zh"] = zh_summary

    return result


def generate_zh_review(title: str, abstract: str, llm_config: dict) -> str:
    """Generate a Chinese summary and evaluation for a paper on demand.

    Returns a markdown-formatted string with summary and review.
    """
    base_url = llm_config.get("base_url", "")
    api_key = llm_config.get("api_key", "")
    if not api_key:
        api_key = os.environ.get(llm_config.get("api_key_env", "LLM_API_KEY"), "")
    model = llm_config.get("model", "")

    if not base_url or not api_key or not model:
        return "LLM 未配置，请先在配置页面设置 LLM 参数。"

    max_abstract_len = 4000
    if len(abstract) > max_abstract_len:
        abstract = abstract[:max_abstract_len] + "..."

    prompt = (
        "你是一位专业的科研助手。请阅读下面的论文标题和摘要，"
        "用中文提供两部分内容：\n"
        "1. **内容概括**：简明扼要地总结这篇论文的核心贡献和方法（2-3句话）。\n"
        "2. **评价**：从创新性、方法严谨性、潜在影响力等角度给出你的专业评价（2-3句话）。\n"
        "请直接输出内容，使用 markdown 格式，不要有多余的寒暄。\n\n"
        f"Title: {title}\nAbstract: {abstract}"
    )

    content, error = _call_llm_with_error(
        base_url, api_key, model,
        [{"role": "user", "content": prompt}],
        timeout=90,
    )
    if error:
        return f"LLM 调用失败：{error}"
    if not content:
        return "LLM 返回内容为空。"
    return content


def batch_summarize(papers: list[dict], llm_config: dict, mode: str = "llm", scope: str = "both") -> list[dict]:
    """Summarize a batch of papers in-place."""
    if mode == "none" or not llm_config.get("base_url"):
        for p in papers:
            p["summary_en"] = ""
            p["summary_zh"] = ""
        return papers

    for i, p in enumerate(papers):
        print(f"[Summarizer] Processing {i + 1}/{len(papers)}: {p.get('title', '')[:40]}...")
        sums = summarize_paper(
            p.get("title", ""),
            p.get("summary", ""),
            llm_config,
            mode=mode,
            scope=scope,
        )
        p["summary_en"] = sums.get("en", "")
        p["summary_zh"] = sums.get("zh", "")
        if i < len(papers) - 1:
            time.sleep(1.5)
    return papers


def translate_keywords(keywords: list[str], llm_config: dict) -> list[str]:
    """Translate Chinese academic keywords to English for arXiv search.

    Returns a list of English keywords.
    """
    base_url = llm_config.get("base_url", "")
    api_key = llm_config.get("api_key", "")
    if not api_key:
        api_key = os.environ.get(llm_config.get("api_key_env", "LLM_API_KEY"), "")
    model = llm_config.get("model", "")

    if not base_url or not api_key or not model:
        return keywords

    text = ", ".join(keywords)
    prompt = (
        "将以下中文科研关键词翻译为适合 arXiv 搜索的英文学术术语。"
        "只返回英文关键词列表，用逗号分隔，不要有任何解释。\n\n"
        f"{text}"
    )
    content, error = _call_llm_with_error(
        base_url, api_key, model,
        [{"role": "user", "content": prompt}],
        timeout=60,
    )
    if error or not content:
        print(f"[Summarizer] Keyword translation failed: {error}, falling back to original keywords.")
        return keywords

    # Parse comma-separated English keywords
    translated = [k.strip() for k in content.split(",") if k.strip()]
    print(f"[Summarizer] Translated keywords: {translated}")
    return translated if translated else keywords
