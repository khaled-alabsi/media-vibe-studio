# <!-- sync: seed/cases.test_model_sampling v3 -->
"""A role's sampling reaches the host as its maker recommends it, and a setting the provider cannot take is refused.

A client that sends only a temperature leaves top-p, top-k, min-p and the penalties to the host's defaults, which are
generic chat values. Measured 2026-09-27 on a 24-frame test (`qwen3.6-35b-a3b-mtp` on LM Studio): the host's defaults
scored 47% to 81% over seven runs, the model card's thinking set 72% to 84% over five. Each provider is sent only the
forms it accepts: an OpenAI-compatible host the OpenAI fields plus the rest in the request body; Ollama and Anthropic
the fields their clients define. A setting a provider cannot take raises, naming it, rather than being dropped.
"""

import argparse
import contextlib
import io

from langchain_core.messages import HumanMessage

from support import harness

import config
from cli import setup_commands
from config import ModelSettings
from models.run_errors import ModelUnavailable
from services import chat_model_service

CARD_SET = {"top_k": 20, "min_p": 0.0, "repeat_penalty": 1.0, "presence_penalty": 0.0}


def _read_sent_body(settings: ModelSettings) -> dict:
    """The request body an OpenAI-compatible host would receive for this role."""

    model = chat_model_service._build(settings)

    return model._get_request_payload([HumanMessage("hi")])


def test_an_openai_compatible_host_is_sent_the_whole_set():
    body = _read_sent_body(ModelSettings(spec="lmstudio:a-model", temperature=0.6, top_p=0.95, sampling=CARD_SET))
    harness.check("top_p and presence_penalty go as the OpenAI fields they are",
                  body.get("top_p") == 0.95 and body.get("presence_penalty") == 0.0, str(body))
    harness.check("top_k, min_p and repeat_penalty go in the request body the host reads",
                  body.get("extra_body") == {"top_k": 20, "min_p": 0.0, "repeat_penalty": 1.0,
                                             "ttl": chat_model_service.LMSTUDIO_LOAD_SECONDS}, str(body.get("extra_body")))
    harness.check("the temperature is kept", body.get("temperature") == 0.6, str(body.get("temperature")))


def test_a_role_without_sampling_sends_nothing_extra():
    body = _read_sent_body(ModelSettings(spec="lmstudio:a-model", temperature=0.6))
    harness.check("no top_p, and LM Studio is sent only how long to keep a model it loads",
                  "top_p" not in body and body.get("extra_body") == {"ttl": chat_model_service.LMSTUDIO_LOAD_SECONDS},
                  str(body))
    other = _read_sent_body(ModelSettings(spec="openai-compatible:a-model", temperature=0.6, base_url="http://localhost:9"))
    harness.check("another OpenAI-compatible host is sent no extra body", not other.get("extra_body"), str(other))


def test_a_streamed_call_still_reports_its_token_counts():
    model = chat_model_service._build(ModelSettings(spec="lmstudio:a-model", temperature=0.6))
    harness.check("an OpenAI-compatible host is asked for the token counts of a streamed reply",
                  model.stream_usage is True, str(model.stream_usage))


def test_a_provider_the_program_has_no_client_for_is_refused_by_name():
    for spec in ("ollama:a-model", "openai:a-model", "anthropic:a-model"):
        try:
            chat_model_service._build(ModelSettings(spec=spec, api_key="k"))
            harness.check(f"{spec} is refused", False)
        except ModelUnavailable as refused:
            harness.check(f"{spec} is refused, naming the provider and the known ones",
                          spec.split(":")[0] in str(refused) and "lmstudio" in str(refused), str(refused))


def test_a_setting_the_provider_cannot_take_is_refused_by_name():
    for spec, key in (("gemini:a-model", "min_p"), ("gemini:a-model", "top_k")):
        try:
            chat_model_service._build(ModelSettings(spec=spec, api_key="k", sampling={key: 1.0}))
            harness.check(f"{spec} with {key} is refused", False)
        except ModelUnavailable as refused:
            harness.check(f"{spec} with {key} is refused, naming the setting and the provider",
                          key in str(refused) and spec.split(":")[0] in str(refused), str(refused))


def test_the_models_command_shows_the_sampling():
    row = chat_model_service.describe_roles()[0]
    harness.check("each role's row carries top_p and the sampling set", "top_p" in row and "sampling" in row, str(row))


def test_the_models_line_prints_the_sampling_when_set():
    """A setting written is only trusted once it is read back: `models` shows what will be sent."""

    role = config.ROLES[0]
    saved = dict(config.settings.models)
    printed = io.StringIO()
    try:
        config.settings.models[role] = ModelSettings(spec="lmstudio:a-model", temperature=0.6, top_p=0.95,
                                                     sampling={"top_k": 20, "min_p": 0.0})
        with contextlib.redirect_stdout(printed):
            setup_commands.cmd_models(argparse.Namespace())
    finally:
        config.settings.models.clear()
        config.settings.models.update(saved)
    line = next((text for text in printed.getvalue().splitlines() if text.strip().startswith(role)), "")
    harness.check("the role's line carries top_p and each sampling key",
                  "top_p=0.95" in line and "top_k=20" in line and "min_p=0" in line, printed.getvalue())


def test_a_misspelt_provider_is_named_as_the_cause_even_when_the_model_sets_sampling():
    try:
        chat_model_service._build(ModelSettings(spec="ollma:a-model", sampling={"top_k": 20}))
        outcome = "built"
    except ModelUnavailable as refused:
        outcome = str(refused)
    harness.check("the refusal says the provider is unknown, not that its sampling cannot be sent",
                  "unknown provider" in outcome and "ollma" in outcome, outcome)


def test_a_misspelt_provider_is_refused_by_name_when_the_model_sets_its_structured_method_too():
    role = config.ROLES[0]
    saved = dict(config.settings.models)
    try:
        config.settings.models[role] = ModelSettings(spec="ollma:a-model", structured_method="function_calling")
        chat_model_service.resolve_structured_method(role)
        outcome = "picked"
    except ModelUnavailable as refused:
        outcome = str(refused)
    finally:
        config.settings.models.clear()
        config.settings.models.update(saved)
    harness.check("the method is not picked for a provider nothing can build",
                  "unknown provider" in outcome and "ollma" in outcome, outcome)
