# test_restore_function.py
#
# The public site's restore function, called over HTTP
#
# Author: Taleh Malikov
##

import http.client
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

cv2 = pytest.importorskip("cv2")
import numpy as np

API = Path(__file__).parents[1] / "api"


@pytest.fixture(scope="module")
def port():
    # Its own process, because the image size limit only applies if set before OpenCV loads.
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    server = subprocess.Popen([sys.executable, str(API / "restore.py"), str(port)])
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            break
        except OSError:
            time.sleep(0.2)
    yield port
    server.terminate()
    server.wait()


def post(port, body, headers=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    connection.request("POST", "/api/restore", body, headers or {})
    response = connection.getresponse()
    return response.status, response.getheader("Content-Type"), response.read()


def test_returns_a_restored_jpeg_of_the_same_size(port):
    photo = np.random.default_rng(1).integers(90, 150, (120, 160, 3), dtype=np.uint8)
    status, content_type, body = post(port, cv2.imencode(".png", photo)[1].tobytes())
    assert (status, content_type) == (200, "image/jpeg")
    assert cv2.imdecode(np.frombuffer(body, np.uint8), cv2.IMREAD_COLOR).shape == photo.shape


def test_rejects_a_file_that_is_not_an_image(port):
    assert post(port, b"not a photo")[0] == 422


def test_rejects_a_small_file_that_unpacks_into_a_huge_image(port):
    huge = cv2.imencode(".png", np.zeros((5000, 5000), dtype=np.uint8))[1].tobytes()
    assert len(huge) < 1_000_000
    assert post(port, huge)[0] == 422


def test_rejects_empty_and_oversized_uploads(port):
    assert post(port, b"")[0] == 400
    assert post(port, b"", {"Content-Length": "9000000"})[0] == 413


def test_uses_the_same_restorer_as_the_aws_worker():
    # Vercel only bundles files under web/, so the restorer is a copy.
    original = API.parents[1] / "docker" / "restorer" / "restore.py"
    assert (API / "_restorer.py").read_text() == original.read_text(), "copy docker/restorer/restore.py to web/api/_restorer.py"
