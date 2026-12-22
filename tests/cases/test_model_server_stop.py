"""A stop sent to the model server lets a running request finish and answer before the server exits."""

from __future__ import annotations

import http.client
import signal
import threading

from support import harness

from cli import serve_models_command
from model_server import http_server
from model_server.host_handles import HostHandles
from models.host_device import HostDeviceSpec

CPU = HostDeviceSpec("cpu", "cpu")
SVG_FORM = (b"--x\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\nunlimited-svg\r\n"
            b"--x\r\nContent-Disposition: form-data; name=\"image\"; filename=\"p.png\"\r\nContent-Type: image/png\r\n\r\n"
            b"PNG\r\n--x--\r\n")


def test_a_stop_while_a_drawing_runs_answers_the_drawing_before_the_server_exits():
    # Defect: the server was restarted while the owner's picture was drawing; the page got a dropped connection
    started, release = threading.Event(), threading.Event()

    def draw_svg(picture_bytes: bytes) -> str:
        started.set()
        release.wait(timeout=10)
        return "<svg/>"

    handles = HostHandles(svg_drawing_model_name="unlimited-svg", draw_svg=draw_svg)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=CPU)
    server.log = lambda line: None
    port = server.server_address[1]

    def serve_until_stopped() -> None:
        # what `cmd_serve_models` does around its loop
        try:
            server.serve_forever()
        finally:
            server.server_close()

    status_list: list[int] = []

    def send_svg() -> None:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        connection.request("POST", "/v1/images/svg", body=SVG_FORM,
                           headers={"Content-Type": "multipart/form-data; boundary=x"})
        response = connection.getresponse()
        response.read()
        status_list.append(response.status)
        connection.close()

    serving = threading.Thread(target=serve_until_stopped)
    serving.start()
    sender = threading.Thread(target=send_svg)
    sender.start()
    started.wait(timeout=10)
    serve_models_command._stop_on_signal(signal.SIGTERM, None, server=server)
    serving.join(timeout=1)
    still_serving_while_drawing = serving.is_alive()
    release.set()
    sender.join(timeout=10)
    serving.join(timeout=10)
    harness.check("after the stop, the server waits while the drawing runs", still_serving_while_drawing is True)
    harness.check("the drawing is answered with 200, never a dropped connection", status_list == [200], str(status_list))
    harness.check("once the drawing is answered, the server exits", serving.is_alive() is False)
