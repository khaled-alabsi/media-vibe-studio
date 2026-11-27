"""A model host that is not running is waited out for minutes; a connection that dropped is retried in seconds. Which
of the two an error is, is read from the error and every error it wraps."""

from support import harness

from services import model_retry_service


def test_an_engine_error_in_the_middle_of_a_reply_is_retried_defect():
    # Defect: LM Studio's engine failed to run its draft model ("Engine protocol predict stream returned an error ...
    # failed to process speculative batch"), no retry marker matched, and a scene designer's call of 20 minutes ended
    # as MODEL_CALL_FAILED and blocked the scene. Fix: that wording is a retried failure like the host's other crash
    # messages.
    error = RuntimeError('APIError: Engine protocol predict stream returned an error: {"code":500,"message":'
                         '"decode() failed: failed to process speculative batch","type":"server_error"}')
    harness.check("the engine error reads as a failure to retry", model_retry_service.looks_like_transport_failure(error))
    harness.check("and not as a host that is down, so seconds of waiting, not minutes",
                  not model_retry_service.looks_like_host_down(error))
    calls = []

    def call():
        calls.append(1)
        if len(calls) < 2:
            raise error
        return "answered"

    settings = model_retry_service.RetrySettings(attempts=3, backoff_s=0.0, sleep=lambda seconds: None)
    harness.check("the second call answers", model_retry_service.call_with_transport_retry(call, settings) == "answered"
                  and len(calls) == 2, str(calls))


def test_a_host_that_is_not_running_gets_the_long_wait():
    harness.check("a refused connection reads as a host that is down",
                  model_retry_service.looks_like_host_down(ConnectionError("[Errno 61] Connection refused")))
    harness.check("a dropped connection does not",
                  not model_retry_service.looks_like_host_down(RuntimeError("Server disconnected")))
    wrapped = RuntimeError("Connection error.")
    wrapped.__cause__ = ConnectionError("[Errno 61] Connection refused")
    harness.check("a client error that wraps a refused socket is a host down, so a restarting host is waited out",
                  model_retry_service.looks_like_host_down(wrapped))
