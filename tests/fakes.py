"""Fakes so tests can run agents without calling a real model.

FakeModel stands in for Gemini inside an ADK agent. It plays back a
script of turns (a text reply, a tool call, or an error), streams text
in chunks when ADK asks it to, and records every request it was sent,
so a test can check how often the model was called and with what.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Sequence
from dataclasses import dataclass, field
from typing import Any

from google.adk.models import LlmCapabilities, LlmRequest, LlmResponse
from google.adk.models.base_llm import BaseLlm
from google.genai import types
from pydantic import PrivateAttr


@dataclass(frozen=True)
class Turn:
    """One scripted model turn. Build them with reply(), call() or fail()."""

    text: str | None = None
    chunks: tuple[str, ...] = ()
    tool: str | None = None
    args: dict[str, Any] = field(default_factory=dict)
    error: Exception | None = None


def reply(*chunks: str) -> Turn:
    """A text reply. Several chunks are streamed one by one when ADK streams."""
    return Turn(text="".join(chunks), chunks=chunks)


def call(tool: str, **args: Any) -> Turn:
    """A turn in which the model calls a tool."""
    return Turn(tool=tool, args=args)


def fail(error: Exception) -> Turn:
    """A turn in which the model raises, as a real one might on an outage."""
    return Turn(error=error)


class ScriptExhaustedError(AssertionError):
    """The agent asked the fake model for more turns than the test scripted."""


class FakeModel(BaseLlm):
    """A scripted stand-in for a real model."""

    model: str = "fake-model"
    _script: list[Turn] = PrivateAttr(default_factory=list)
    _requests: list[LlmRequest] = PrivateAttr(default_factory=list)

    def __init__(self, script: Sequence[Turn], **data: Any) -> None:
        super().__init__(**data)
        self._script = list(script)

    @property
    def capabilities(self) -> LlmCapabilities:
        return LlmCapabilities(output_schema_and_tools=True)

    @property
    def requests(self) -> list[LlmRequest]:
        """Every request the model was sent, in order."""
        return list(self._requests)

    @property
    def call_count(self) -> int:
        return len(self._requests)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        self._requests.append(llm_request)
        if not self._script:
            raise ScriptExhaustedError(f"no scripted turn left for call {self.call_count}")
        turn = self._script.pop(0)
        if turn.error is not None:
            raise turn.error
        if turn.tool is not None:
            part = types.Part(function_call=types.FunctionCall(name=turn.tool, args=turn.args))
            yield LlmResponse(content=types.Content(role="model", parts=[part]))
            return
        if stream and len(turn.chunks) > 1:
            for chunk in turn.chunks:
                content = types.Content(role="model", parts=[types.Part(text=chunk)])
                yield LlmResponse(content=content, partial=True)
        content = types.Content(role="model", parts=[types.Part(text=turn.text)])
        yield LlmResponse(content=content, partial=False)
