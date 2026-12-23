# restore.py
#
# POST /api/restore: a photo in the request body, the restored JPEG back.
# Runs the same restorer as the AWS worker. Nothing is stored or logged
# about the photo; it exists only in memory while the request runs.
#
# Local use: python api/restore.py  (listens on port 8010)
#
# Author: Taleh Malikov
##

import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Must be set before OpenCV loads: refuses small files that unpack into huge images.
os.environ["OPENCV_IO_MAX_IMAGE_PIXELS"] = str(12_000_000)

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _restorer import restore

# Vercel rejects request and response bodies over 4.5 MB.
MAX_BYTES = 4_400_000


class BadPhoto(Exception):
    """The upload can't be restored; the message is shown to the visitor."""


def restore_bytes(data):
    """
    :param data: the uploaded image file
    :return: the restored photo as JPEG bytes
    """
    try:
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:
        image = None
    if image is None:
        raise BadPhoto("That file isn't a photo we can read. Try a JPG, PNG or WebP.")
    if min(image.shape[:2]) < 16:
        raise BadPhoto("That photo is too small to restore.")

    result = restore(image)
    for quality in (92, 80, 60):
        jpeg = cv2.imencode(".jpg", result, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes()
        if len(jpeg) <= MAX_BYTES:
            return jpeg
    raise BadPhoto("The restored photo is too large to send back. Try a smaller one.")


class handler(BaseHTTPRequestHandler):
    """The name Vercel's Python runtime looks for."""

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return self.reply(400, b"No photo was sent.")
        if length > MAX_BYTES:
            return self.reply(413, b"That photo is too large.")
        try:
            self.reply(200, restore_bytes(self.rfile.read(length)), "image/jpeg")
        except BadPhoto as error:
            self.reply(422, str(error).encode())

    def reply(self, status, body, content_type="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8010
    ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
