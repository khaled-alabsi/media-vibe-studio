"""Frees a model the server holds in memory once nobody used it for its idle time: one idle time for every model in the
settings file (`modelServer.idleMinutes`), and a model's own value (`modelServer.idleMinutesByModel`) replaces it."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from model_server import multipart_form
from model_server.model_residency import ModelResidencySpec
from model_server.model_residency import SERVER_CONTROL
from model_server.route_request import RouteRequest

CHECK_EVERY_SECONDS = 30                                      # how often the server looks for a model past its idle time


@dataclass(frozen=True)
class IdlePolicy:
    default_minutes: float                                    # 0: a model is never freed for being unused
    minutes_by_model: dict[str, float] = field(default_factory=dict)


class ModelUseClock:
    """When each model was last used, and which models run now, by id; safe to use from every request's thread."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last_use_dict: dict[str, float] = {}
        self._running_count_dict: dict[str, int] = {}

    def start_run(self,
                  model_id_list: list[str]) -> None:
        with self._lock:
            for model_id in model_id_list:
                self._running_count_dict[model_id] = self._running_count_dict.get(model_id, 0) + 1

    def end_run(self,
                model_id_list: list[str]) -> None:
        with self._lock:
            for model_id in model_id_list:
                self._running_count_dict[model_id] = max(0, self._running_count_dict.get(model_id, 0) - 1)

    def is_running(self,
                   model_id: str) -> bool:
        with self._lock:
            return self._running_count_dict.get(model_id, 0) > 0

    def mark_used(self,
                  model_id: str,
                  at: float) -> None:
        with self._lock:
            self._last_use_dict[model_id] = at

    def find_last_use(self,
                      model_id: str) -> float | None:
        with self._lock:
            return self._last_use_dict.get(model_id)


def _read_model_field(request: RouteRequest) -> str | None:
    """Give me the `model` a JSON or multipart request names, or None."""

    if request.content_type.lower().startswith("application/json"):
        try:
            body = json.loads(request.body or b"{}")
        except ValueError:
            return None
        model = body.get("model") if isinstance(body, dict) else None
        return model if isinstance(model, str) and model else None
    if request.content_type.lower().startswith("multipart/form-data"):
        try:
            form = multipart_form.read_multipart_form(content_type=request.content_type, body=request.body)
        except multipart_form.MultipartFormRefusedError:
            return None
        return form.field_dict.get("model") or None

    return None


def find_idle_minutes(model_id: str,
                      policy: IdlePolicy) -> float:
    """Give me the minutes a model may stay in memory unused: its own value when the settings name it, else the default."""

    return policy.minutes_by_model.get(model_id, policy.default_minutes)


def find_used_model_list(request: RouteRequest,
                         method: str,
                         kind: str,
                         residency_dict: dict[str, ModelResidencySpec],
                         models_prefix: str) -> list[str]:
    """Give me the models a request used: the one a load (`PATCH /v1/models/<id>`) names, the one a run's `model` names,
    or, when a run names none, every model of its kind now in memory."""

    if method == "PATCH" and request.path.startswith(models_prefix):
        return [request.path[len(models_prefix):]]
    if method != "POST" or not kind:
        return []
    named = _read_model_field(request=request)
    if named is not None and named in residency_dict:
        return [named]

    return [residency.model_id for residency in residency_dict.values()
            if residency.kind == kind and residency.memory_control == SERVER_CONTROL and residency.is_loaded()]


def free_idle_models(residency_dict: dict[str, ModelResidencySpec],
                     use_clock: ModelUseClock,
                     policy: IdlePolicy,
                     model_lock: threading.Lock,
                     now: float) -> list[str]:
    """Free every model in memory that went unused longer than its idle time, and give me their ids. A model first seen in
    memory counts as used now. A model that is running (the model lock is held) waits for the next check."""

    freed_list = []
    for residency in residency_dict.values():
        if residency.memory_control != SERVER_CONTROL or residency.unload is None or residency.is_loaded() is not True:
            continue
        last_use = use_clock.find_last_use(model_id=residency.model_id)
        if last_use is None:
            use_clock.mark_used(model_id=residency.model_id, at=now)
            continue
        idle_minutes = find_idle_minutes(model_id=residency.model_id, policy=policy)
        if idle_minutes <= 0 or now - last_use < idle_minutes * 60:
            continue
        if not model_lock.acquire(blocking=False):
            continue
        try:
            residency.unload()
        finally:
            model_lock.release()
        freed_list.append(residency.model_id)

    return freed_list


def start_idle_watch(residency_dict: dict[str, ModelResidencySpec],
                     use_clock: ModelUseClock,
                     policy: IdlePolicy,
                     model_lock: threading.Lock,
                     log: Callable[[str], None],
                     check_every_seconds: float = CHECK_EVERY_SECONDS) -> threading.Thread:
    """Start the background check that frees idle models every `check_every_seconds`, for as long as the server runs."""

    def watch() -> None:                                      # the thread's one-use body: it closes over the arguments
        while True:
            time.sleep(check_every_seconds)
            for model_id in free_idle_models(residency_dict=residency_dict, use_clock=use_clock, policy=policy,
                                             model_lock=model_lock, now=time.time()):
                log(f"freed {model_id} from memory: unused for its idle time "
                    f"({find_idle_minutes(model_id=model_id, policy=policy):g} min)")

    thread = threading.Thread(target=watch, name="idle-model-watch", daemon=True)
    thread.start()

    return thread
