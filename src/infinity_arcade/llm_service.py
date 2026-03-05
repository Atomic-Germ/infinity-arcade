import asyncio
import logging
import re
import tempfile
from dataclasses import dataclass
from typing import AsyncGenerator, Optional, Union

import httpx
from openai import AsyncOpenAI

from infinity_arcade.local_llm_client import LocalLLMBackend
from infinity_arcade import arcade_config


logger = logging.getLogger("infinity_arcade.main")


@dataclass
class ExtractedCode:
    """Represents successfully extracted Python code from an LLM response."""

    code: str
    length: int

    def __post_init__(self):
        if not self.code or not isinstance(self.code, str):
            raise ValueError("Code must be a non-empty string")
        if self.length != len(self.code):
            raise ValueError("Length must match the actual code length")

    def __str__(self) -> str:
        return self.code


async def generate_game_title(
    lemonade_handle: LocalLLMBackend, model: str, prompt: str
) -> str:
    logger.debug(f"Generating title for prompt: {prompt[:50]}...")

    try:
        # pylint: disable=line-too-long
        title_prompt = f"""Generate a short game title (2-3 words maximum) for this game concept: "{prompt}"

Requirements:
- EXACTLY 2-3 words only
- Should be catchy and describe the game
- No punctuation except spaces
- Examples: "Snake Game", "Space Shooter", "Puzzle Master", "Racing Fun"

Return ONLY the title, nothing else."""

        messages = [
            {
                "role": "system",
                "content": "You are a game title generator. Return only the title, nothing else.",
            },
            {"role": "user", "content": title_prompt},
        ]

        async with httpx.AsyncClient(timeout=arcade_config.get("title_timeout")) as client:
            response = await client.post(
                f"{lemonade_handle.url}/v1/chat/completions",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": False,
                    "max_tokens": arcade_config.get("title_max_tokens"),
                    "temperature": arcade_config.get("title_temperature"),
                },
                headers={"Content-Type": "application/json"},
            )

            if response.status_code == 200:
                data = response.json()
                if "choices" in data and len(data["choices"]) > 0:
                    title = data["choices"][0]["message"]["content"].strip()
                    title = title.strip("\"'").split("\n")[0].strip()
                    words = title.split()[:3]
                    final_title = " ".join(words)
                    logger.debug(f"Generated title: {final_title}")
                    return final_title
    except Exception as e:
        logger.warning(f"Failed to generate title: {e}")

    fallback_title = " ".join(prompt.split()[:3]).title()
    logger.debug(f"Using fallback title: {fallback_title}")
    return fallback_title


def _extract_python_code(llm_response: str) -> Optional[ExtractedCode]:
    logger.debug(f"Extracting Python code from response of length {len(llm_response)}")

    logger.debug(f"Response start: {repr(llm_response[:500])}")
    logger.debug(f"Response end: {repr(llm_response[-500:])}")

    # ── Strategy 1: fenced code blocks ──────────────────────────────────
    patterns = [
        r"```python\s*\n(.*?)\n```",
        r"```py\s*\n(.*?)\n```",
        r"```\s*\n(.*?)\n```",
    ]

    valid_code_blocks = []
    for i, pattern in enumerate(patterns):
        logger.debug(f"Trying pattern {i+1}: {pattern}")
        matches = re.findall(pattern, llm_response, re.DOTALL)
        for match in matches:
            code = match.strip()
            logger.debug(f"Found code block with pattern {i+1}, length: {len(code)}")
            logger.debug(f"Extracted code start: {repr(code[:200])}")
            if "pygame" in code.lower():
                logger.debug("Code contains pygame, validation passed")
                valid_code_blocks.append(code)
            else:
                logger.warning("Code block found but doesn't contain pygame")
                logger.debug(f"Code content (first 300 chars): {repr(code[:300])}")

    if valid_code_blocks:
        longest_code = max(valid_code_blocks, key=len)
        logger.debug(f"Selected longest pygame code block, length: {len(longest_code)}")
        return ExtractedCode(code=longest_code, length=len(longest_code))

    # ── Strategy 2: anchor-based heuristic (no fences) ──────────────────
    # Some LLMs omit code fences entirely.  Try to locate the code by
    # scanning for a plausible start anchor and an end anchor.
    logger.info("No fenced code blocks found — trying anchor-based extraction")

    # Start anchors: common first lines of a pygame script
    start_anchors = [
        r"^import pygame",
        r"^#!/usr/bin/env python",
        r"^from pygame",
        r"^import sys\b",
    ]
    # End anchors: common final statements
    end_anchors = [
        r"pygame\.quit\(\)",
        r"sys\.exit\(\)",
        r"quit\(\)",
    ]

    # Find the earliest start anchor
    start_idx: int | None = None
    for anchor in start_anchors:
        m = re.search(anchor, llm_response, re.MULTILINE)
        if m and (start_idx is None or m.start() < start_idx):
            start_idx = m.start()

    # Find the latest end anchor
    end_idx: int | None = None
    for anchor in end_anchors:
        for m in re.finditer(anchor, llm_response):
            # Include the rest of the line after the match
            line_end = llm_response.find("\n", m.end())
            pos = line_end if line_end != -1 else len(llm_response)
            if end_idx is None or pos > end_idx:
                end_idx = pos

    if start_idx is not None and end_idx is not None and end_idx > start_idx:
        candidate = llm_response[start_idx:end_idx].strip()
        if "pygame" in candidate.lower() and len(candidate) > 100:
            logger.info(
                f"Anchor-based extraction found candidate, length: {len(candidate)}"
            )
            return ExtractedCode(code=candidate, length=len(candidate))

    # ── Strategy 3: largest fenced block regardless of pygame ───────────
    # Last resort — take the biggest fenced block even without pygame keyword
    all_code_blocks = re.findall(r"```.*?\n(.*?)\n```", llm_response, re.DOTALL)
    logger.debug(f"Total code blocks found: {len(all_code_blocks)}")
    for i, block in enumerate(all_code_blocks):
        logger.debug(
            f"Block {i+1} length: {len(block)}, starts with: {repr(block[:100])}"
        )
    if all_code_blocks:
        longest = max(all_code_blocks, key=len).strip()
        if len(longest) > 100:
            logger.warning(
                "Using largest code block as fallback (no pygame keyword found)"
            )
            return ExtractedCode(code=longest, length=len(longest))

    logger.error("No valid Python code found in response by any strategy")
    return None


async def generate_game_code_with_llm(
    lemonade_handle: LocalLLMBackend,
    model: str,
    mode: str,
    content: str,
    mode_data: str | None = None,
) -> Union[str, ExtractedCode, None]:
    if mode == "create":
        # pylint: disable=line-too-long
        system_prompt = arcade_config.get("system_prompt_create")

        user_prompt = f"Create a game: {content}"
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    elif mode == "debug":

        system_prompt = arcade_config.get("system_prompt_debug")

        user_prompt = f"""Error:
{mode_data}

Script with error:
```python
{content}
```

Please fix the bug and provide the corrected code.
"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    elif mode == "remix":
        system_prompt = arcade_config.get("system_prompt_remix")

        user_prompt = f"""Here is the existing game code:

```python
{content}
```

Please modify this game according to this request: {mode_data}

Provide the complete modified game code."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    else:
        logger.error(f"Invalid mode: {mode}")
        yield None
        return

    logger.debug(f"=== OpenAI Messages Debug for {mode} mode ===")
    logger.debug(f"Number of messages: {len(messages)}")
    for i, message in enumerate(messages):
        role = message["role"]
        content_text = message["content"]
        content_length = len(content_text)
        logger.debug(
            f"Message {i+1} - Role: {role}, Content length: {content_length} chars"
        )
        if content_length <= 300:
            logger.debug(f"Message {i+1} - Full content: {repr(content_text)}")
        else:
            logger.debug(f"Message {i+1} - Content start: {repr(content_text[:200])}")
            logger.debug(f"Message {i+1} - Content end: {repr(content_text[-100:])}")
    logger.debug("=== End OpenAI Messages Debug ===")

    try:
        # ----------------------------------------------------------------
        # llama-cpp-python backend: run synchronous inference in executor
        # ----------------------------------------------------------------
        if lemonade_handle.backend_type == lemonade_handle.BACKEND_LLAMA_CPP:
            llm = lemonade_handle.llama_cpp_instance
            loop = asyncio.get_event_loop()

            def _run_llama_cpp():
                return llm.create_chat_completion(
                    messages=messages,
                    max_tokens=arcade_config.get("max_tokens"),
                    temperature=arcade_config.get("temperature"),
                    top_p=arcade_config.get("top_p"),
                    stream=False,
                )

            result = await loop.run_in_executor(None, _run_llama_cpp)
            full_response: str = result["choices"][0]["message"]["content"]
            yield full_response

        # ----------------------------------------------------------------
        # llama-server / OpenAI-compatible backend
        # ----------------------------------------------------------------
        else:
            openai_client = AsyncOpenAI(
                base_url=f"{lemonade_handle.url}/v1",
                api_key="dummy",
                timeout=arcade_config.get("request_timeout"),
            )

            response = await openai_client.chat.completions.create(
                model=model,
                messages=messages,
                stream=True,
                max_tokens=arcade_config.get("max_tokens"),
                temperature=arcade_config.get("temperature"),
                top_p=arcade_config.get("top_p"),
            )

            full_response = ""
            async for chunk in response:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if delta.content is not None:
                        content_chunk = delta.content
                        full_response += content_chunk
                        yield content_chunk

        # Save the complete LLM response to a temporary file for debugging
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=f"_llm_response_{mode}.txt",
                delete=False,
                encoding="utf-8",
            ) as temp_file:
                temp_file.write(full_response)
                temp_file_path = temp_file.name
            logger.info(
                f"DEBUG: Complete LLM response for {mode} mode saved to: {temp_file_path}"
            )
            logger.debug(f"Full response length: {len(full_response)} characters")
        except Exception as e:
            logger.error(f"Failed to save LLM response to temp file: {e}")

        extracted_code = _extract_python_code(full_response)
        if extracted_code:
            logger.debug(f"Successfully extracted code for {mode} mode")
            yield extracted_code
        else:
            logger.error(f"Could not extract code from LLM response in {mode} mode")
            yield None
    except Exception as e:
        logger.error(f"Error calling LLM for {mode}: {e}")
        yield None


class LLMService:
    """Centralized service for all LLM-related operations used by the arcade."""

    def __init__(self, lemonade_handle: LocalLLMBackend, model: str):
        self._lemonade_handle = lemonade_handle
        self._model = model

    async def stream_game_code(
        self, mode: str, content: str, mode_data: str | None = None
    ) -> AsyncGenerator[Union[str, ExtractedCode, None], None]:
        async for chunk in generate_game_code_with_llm(
            self._lemonade_handle, self._model, mode, content, mode_data
        ):
            yield chunk

    async def generate_title(self, prompt: str) -> str:
        return await generate_game_title(self._lemonade_handle, self._model, prompt)
