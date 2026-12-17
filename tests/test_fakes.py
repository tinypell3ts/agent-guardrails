"""The fake model runs real ADK agents offline: tool calls, streaming and errors."""

from __future__ import annotations

import asyncio

import pytest
from google.adk.agents import Agent, RunConfig
from google.adk.agents.run_config import StreamingMode
from google.adk.events import Event
from google.adk.runners import InMemoryRunner
from google.genai import types

from tests.fakes import FakeModel, ScriptExhaustedError, call, fail, reply


def lookup(topic: str) -> dict[str, str]:
    """Look up a made-up fact about a topic."""
    return {"topic": topic, "fact": "made up for the test"}


def run(agent: Agent, message: str, streaming: bool = False) -> list[Event]:
    async def go() -> list[Event]:
        runner = InMemoryRunner(agent=agent, app_name="tests")
        session = await runner.session_service.create_session(app_name="tests", user_id="u")
        mode = StreamingMode.SSE if streaming else StreamingMode.NONE
        events = []
        async for event in runner.run_async(
            user_id="u",
            session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part(text=message)]),
            run_config=RunConfig(streaming_mode=mode),
        ):
            events.append(event)
        return events

    return asyncio.run(go())


def texts(events: list[Event], partial: bool) -> list[str]:
    return [
        part.text
        for event in events
        if bool(event.partial) == partial and event.content and event.content.parts
        for part in event.content.parts
        if part.text
    ]


def test_an_agent_calls_a_tool_then_answers() -> None:
    model = FakeModel([call("lookup", topic="tides"), reply("Tides follow the moon.")])
    agent = Agent(name="helper", model=model, instruction="Help.", tools=[lookup])

    events = run(agent, "Tell me about tides")

    responses = [
        part.function_response.response
        for event in events
        for part in (event.content.parts if event.content else [])
        if part.function_response
    ]
    assert responses == [{"topic": "tides", "fact": "made up for the test"}]
    assert texts(events, partial=False) == ["Tides follow the moon."]
    assert model.call_count == 2


def test_a_streamed_reply_arrives_in_chunks_then_whole() -> None:
    model = FakeModel([reply("Tides ", "follow ", "the moon.")])
    agent = Agent(name="helper", model=model, instruction="Help.")

    events = run(agent, "Tell me about tides", streaming=True)

    assert texts(events, partial=True) == ["Tides ", "follow ", "the moon."]
    assert texts(events, partial=False) == ["Tides follow the moon."]


def test_the_model_sees_the_users_message() -> None:
    model = FakeModel([reply("Hello.")])
    run(Agent(name="helper", model=model, instruction="Help."), "Hi there")

    [request] = model.requests
    said = [part.text for content in request.contents for part in content.parts or [] if part.text]
    assert "Hi there" in said


def test_a_scripted_error_is_raised() -> None:
    model = FakeModel([fail(TimeoutError("model timed out"))])
    with pytest.raises(TimeoutError, match="model timed out"):
        run(Agent(name="helper", model=model, instruction="Help."), "Hi")


def test_running_past_the_script_fails_loudly() -> None:
    model = FakeModel([])
    with pytest.raises(ScriptExhaustedError):
        run(Agent(name="helper", model=model, instruction="Help."), "Hi")
