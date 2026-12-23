# <!-- sync: seed/services.chat_model_service v5 -->
"""The only place a chat model is constructed.

Nothing else imports a provider class. Once `num_ctx`, a temperature and a structured-output method
are duplicated across files, "swap the model" becomes a search-and-replace with a tail of missed call
sites, and the ones you miss are the ones that fail on item 40 of 60.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from functools import lru_cache
from typing import Any

from langchain_core.language_models import BaseChatModel

import config
from services import harness_chat_client
from services import model_endpoint_client
from services import model_retry_service
from services.retrying_chat_client import RetryingOpenAICompatibleChatModel
from config import ModelSettings
from models.run_errors import ModelUnavailable

__all__ = ["get_model", "resolve_structured_method", "describe_roles", "probe_hosts"]


# Which structured-output method a provider can actually honour. Measured, not assumed - see
# the creator's references/verified-api.md. Every provider here is a server named by URL that speaks the OpenAI shape
# (`lmstudio` and the others are names for the same client), or an agent outside the program (`harness`).
_STRUCTURED_DEFAULT = {
    # Measured on LM Studio, 35B model: a forced tool call generated at 0.9-1.7 tokens/s, a prompted JSON reply at ~41
    "lmstudio": "prompted",
    "llamacpp": "prompted",                                   # the same grammar sampler as LM Studio's GGUF engine
    "openai-compatible": "prompted",                          # an unknown host: the one method every host can serve
    "openrouter": "function_calling",
    "gemini": "json_schema",
    "harness": "prompted",                                    # an agent outside d2v answers; it reads the schema as text
}

# The OpenAI-compatible providers this module builds with one client: their default address and key variable.
# A local host needs no key; a remote one reads it from the environment, never from a settings file.
_COMPATIBLE_HOSTS = {
    "lmstudio": (None, None),                                 # address from `lmstudio_base_url`
    "llamacpp": (None, None),                                 # address from `llamacpp_base_url`
    "openai-compatible": (None, None),                        # address and key variable from the role's settings
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY"),
}

# Which sampling settings each provider takes beyond `top_p`, and how: as a field of its client, or (an
# OpenAI-compatible host) in the request body, where the host reads what the OpenAI schema lacks. A key outside a
# provider's two rows is refused by name, never dropped: a setting written and not sent looks exactly like one that
# made no difference.
_SAMPLING_FIELDS = {
    "lmstudio": ("presence_penalty", "frequency_penalty", "seed"),
    "llamacpp": ("presence_penalty", "frequency_penalty", "seed"),
    "openai-compatible": ("presence_penalty", "frequency_penalty", "seed"),
    "openrouter": ("presence_penalty", "frequency_penalty", "seed"),
    "gemini": ("seed",),
}
_SAMPLING_BODY = {
    "lmstudio": ("top_k", "min_p", "repeat_penalty"),
    "llamacpp": ("top_k", "min_p", "repeat_penalty"),
    "openai-compatible": ("top_k", "min_p", "repeat_penalty"),
    "openrouter": ("top_k", "min_p", "repeat_penalty"),
}


def _split(spec: str) -> tuple[str, str]:
    """`provider:model` -> (provider, model). A model name may itself contain colons."""

    # `lmstudio:qwen3.6-35b-a3b-mtp` -> ("lmstudio", "qwen3.6-35b-a3b-mtp")

    provider, _, model = spec.partition(":")
    if not provider or not model:
        raise ModelUnavailable(
            f"model spec {spec!r} is not `provider:model` - e.g. `lmstudio:qwen3.6-35b-a3b-mtp`"
        )

    return provider, model


def _split_known_spec(cfg: ModelSettings) -> tuple[str, str]:
    """`(provider, model)` of the model's spec; a provider this module cannot build is refused by name, with the ones it
    can. Checked before anything else reads the provider: a misspelt one was reported as "sampling cannot be sent", and
    a structured method was picked for it."""

    provider, model = _split(cfg.spec)
    if provider not in _STRUCTURED_DEFAULT:
        raise ModelUnavailable(f"unknown provider {provider!r} in {cfg.spec!r}. Known: "
                               f"{', '.join(sorted(_STRUCTURED_DEFAULT))}")

    return provider, model


def resolve_structured_method(role: str) -> str:
    """The structured-output method to pass to `with_structured_output` for this role."""

    # Never leave this to the library default on a local model.

    cfg = config.settings.resolve_model_for(role)
    provider, _ = _split_known_spec(cfg)

    return cfg.structured_method or _STRUCTURED_DEFAULT[provider]


def _build_sampling_kwargs(provider: str,
                           cfg: ModelSettings) -> dict[str, Any]:
    """The client arguments that carry a role's sampling: `top_p`, the provider's own fields, and for an
    OpenAI-compatible host the rest in `extra_body`. Raises `ModelUnavailable` on a key the provider cannot take."""

    fields = _SAMPLING_FIELDS.get(provider, ())
    body_keys = _SAMPLING_BODY.get(provider, ())
    refused = sorted(set(cfg.sampling) - set(fields) - set(body_keys))
    if refused:
        raise ModelUnavailable(f"sampling {', '.join(refused)} cannot be sent to provider {provider!r}: it takes "
                               f"{', '.join(fields + body_keys) or 'none beyond top_p'}")
    kwargs: dict[str, Any] = {key: setting for key, setting in cfg.sampling.items() if key in fields}
    if cfg.top_p is not None:
        kwargs["top_p"] = cfg.top_p
    body = {key: setting for key, setting in cfg.sampling.items() if key in body_keys}
    if body:
        kwargs["extra_body"] = body

    return kwargs


# How long LM Studio keeps a model it loads for a request, idle. Its default is an hour: a model loaded for a run that
# had been unloaded (to free memory for another program) was unloaded again an hour on, in the middle of a request
LMSTUDIO_LOAD_SECONDS = 86_400
# How long a harness request waits when its role names no timeout: an agent writing a whole plan takes minutes
HARNESS_DEADLINE_S = 3600.0


def _build(cfg: ModelSettings) -> BaseChatModel:
    provider, model = _split_known_spec(cfg)
    if provider == "harness":
        # an agent answers, so no sampling setting reaches anything; the role's timeout is how long a request waits
        return harness_chat_client.HarnessChatModel(request_dir=config.HARNESS_DIR,
                                                    deadline_s=float(cfg.request_timeout_s or HARNESS_DEADLINE_S))
    sampling = _build_sampling_kwargs(provider, cfg)
    if provider == "lmstudio":
        sampling["extra_body"] = {**sampling.get("extra_body", {}), "ttl": LMSTUDIO_LOAD_SECONDS}

    if provider in _COMPATIBLE_HOSTS:
        default_base, default_key_env = _COMPATIBLE_HOSTS[provider]
        local_bases = {"lmstudio": config.settings.lmstudio_base_url, "llamacpp": config.settings.llamacpp_base_url}
        base = cfg.base_url or default_base or local_bases.get(provider)
        if not base:
            raise ModelUnavailable(
                f"provider {provider!r} needs a base_url - set it in playbook.local.json"
            )
        key_env = cfg.api_key_env or default_key_env
        api_key = cfg.api_key or (os.environ.get(key_env) if key_env else None)
        if key_env and not api_key:
            raise ModelUnavailable(f"provider {provider!r} needs its key in the environment variable {key_env}")
        if cfg.reasoning_effort is not None:
            sampling["extra_body"] = {**sampling.get("extra_body", {}), "reasoning_effort": cfg.reasoning_effort}
        # `api_key` is required even when the host ignores it: the client refuses to construct
        # without one. `base_url`/`api_key` are aliases of openai_api_base/openai_api_key - a
        # model_fields dump does not show them, but they work.
        # `timeout` is the liveness floor, under the field name THIS client uses. It has to be set on every
        # provider: `attempt_timeout_s`
        # is checked before a model call, so it can never end one that never returns, and without a
        # client timeout a wedged host hangs the attempt for the life of the process.
        # NOT plain `ChatOpenAI`: it targets the official OpenAI schema and drops every field a
        # third-party host adds, `reasoning_content` among them - so a thinking model's thinking
        # never reaches `messages.jsonl`. A local host decides for itself whether it separates thinking, and this
        # client logs it whenever it does. `stream_usage`: a streamed call still reports its token counts, which
        # the host sends only when asked for them (the Node client asks by default).

        # A model server drops sockets on the longest generations - the ones that cost the most to redo. Retrying the
        # REQUEST is safe because a model call has no side effect of its own: the tools it asks for run after the reply
        # comes back. Retrying the ATTEMPT instead throws away every read, write and line of reasoning the worker built.
        return RetryingOpenAICompatibleChatModel(
            model=model, base_url=base, api_key=api_key or "not-needed",
            temperature=cfg.temperature, max_tokens=cfg.max_tokens,
            timeout=cfg.request_timeout_s, stream_usage=True, **sampling,
            retry_settings=model_retry_service.RetrySettings(
                attempts=getattr(cfg, "request_retries", 3),
                backoff_s=getattr(cfg, "request_retry_backoff_s", 5.0)))

    raise ModelUnavailable(f"provider {provider!r} is known but this module builds no client for it")


@lru_cache(maxsize=None)
def get_model(role: str) -> BaseChatModel:
    """The model for a role, built once. Raises `ModelUnavailable`; never falls back silently."""

    if role not in config.ROLES and role != "default":
        raise ModelUnavailable(
            f"unknown role {role!r}. Known roles: {', '.join(config.ROLES)}"
        )

    return _build(config.settings.resolve_model_for(role))


def find_role_spec(role: str) -> str:
    """The model a role calls, as `provider:name` (`lmstudio:zai-org/glm-4.7-flash`)."""

    return config.settings.resolve_model_for(role).spec


def describe_roles() -> list[dict[str, Any]]:
    """What `models` prints: each role, what it resolved to, and the effective settings."""

    # Answers "what is actually going to run" without starting a run.

    rows = []
    for role in config.ROLES:
        cfg = config.settings.resolve_model_for(role)
        provider, model = _split(cfg.spec)
        # an agent answers a harness role: no sampling setting or context window reaches it, so none is listed
        is_model_call = provider != "harness"
        rows.append({
            "role": role,
            "provider": provider,
            "model": model,
            "explicit": role in config.settings.models,
            "temperature": cfg.temperature if is_model_call else None,
            "top_p": cfg.top_p if is_model_call else None,
            "sampling": dict(cfg.sampling) if is_model_call else {},
            "num_ctx": cfg.num_ctx if is_model_call else None,
            "structured_method": resolve_structured_method(role),
        })

    return rows


def probe_hosts() -> list[dict[str, Any]]:
    """What `probe` prints: is each configured host reachable, and if not, why."""

    # An unreachable optional backend is the normal state, so it is reported as a sentence naming the
    # host - never as a stack trace.

    endpoints: dict[str, str] = {}
    for role in config.ROLES:
        cfg = config.settings.resolve_model_for(role)
        provider, _ = _split(cfg.spec)
        local_bases = {"lmstudio": config.settings.lmstudio_base_url, "llamacpp": config.settings.llamacpp_base_url}
        if provider in ("lmstudio", "llamacpp", "openai-compatible"):
            # a remote API (OpenRouter, Gemini, OpenAI) is not probed: listing its models costs a keyed request
            base = cfg.base_url or local_bases.get(provider)
            if base:
                endpoints[base] = provider

    results = []
    for base, provider in sorted(endpoints.items()):
        url = f"{base.rstrip('/')}/models"
        try:
            with urllib.request.urlopen(url, timeout=5, context=model_endpoint_client.build_certificate_context()) as response:
                payload = json.loads(response.read().decode("utf-8"))
            available = [m["id"] for m in payload.get("data", [])]
            results.append({"host": base, "provider": provider, "reachable": True,
                            "models": available})
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            results.append({"host": base, "provider": provider, "reachable": False,
                            "detail": f"{base} did not answer: {exc}"})
        except (ValueError, KeyError) as exc:
            results.append({"host": base, "provider": provider, "reachable": False,
                            "detail": f"{base} answered but not in the expected shape: {exc}"})

    return results
