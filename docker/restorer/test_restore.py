# test_restore.py
#
# Tests for the photo restorer, run on a synthetic photo with known damage
#
# Author: Taleh Malikov
##

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")

SCRIPT = Path(__file__).with_name("restore.py")
_spec = importlib.util.spec_from_file_location("photo_restorer", SCRIPT)
restorer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(restorer)


def _smooth_photo():
    row = np.linspace(60, 160, 480, dtype=np.uint8)
    return cv2.merge([np.tile(row, (360, 1))] * 3)


def test_scratch_is_found_and_the_rest_is_left_alone():
    image = _smooth_photo()
    cv2.line(image, (100, 20), (110, 340), (255, 255, 255), 2)
    mask = restorer.damage_mask(image)
    assert mask[180, 105] == 255
    assert (mask[:, 200:] == 0).all()


def test_fading_correction_removes_a_yellow_cast():
    gray = _smooth_photo().astype(np.float32)
    faded = np.clip(gray * (0.5, 0.8, 0.9) + (20, 50, 60), 0, 255).astype(np.uint8)
    fixed = restorer.correct_fading(faded)

    def cast(image):
        return np.ptp(image.reshape(-1, 3).mean(axis=0))

    assert cast(fixed) < cast(faded) / 3
    assert fixed.std() > faded.std()


def test_large_photo_is_downscaled():
    assert max(restorer.limit_size(np.zeros((100, 6000, 3), np.uint8)).shape) == restorer.MAX_SIDE


def test_command_writes_the_file_the_worker_expects(tmp_path):
    photo = tmp_path / "photo"  # the worker saves uploads without an extension
    photo.write_bytes(cv2.imencode(".jpg", _smooth_photo())[1].tobytes())
    subprocess.run([sys.executable, str(SCRIPT), str(photo)], check=True)
    assert cv2.imread(f"{photo}.restored.jpg").shape == (360, 480, 3)


def test_command_fails_on_something_that_is_not_an_image(tmp_path):
    bad = tmp_path / "photo"
    bad.write_text("not an image")
    assert subprocess.run([sys.executable, str(SCRIPT), str(bad)]).returncode == 1
