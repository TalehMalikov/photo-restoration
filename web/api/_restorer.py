#!/usr/bin/env python3
# restore.py
#
# The photo restorer the worker invokes at RESTORER_COMMAND. Classical
# image processing with OpenCV, so it needs no GPU and no model weights:
#
#   1. repair   - find thin scratches/specks and inpaint them
#   2. denoise  - remove grain and scan noise
#   3. colour   - undo a fading colour cast and stretch the tonal range
#   4. contrast - lift local contrast, then sharpen lightly
#
# It improves faded, noisy, lightly scratched photos. It can't reinvent
# missing faces or large torn areas - for that, point RESTORER_COMMAND at
# a model-based tool with the same interface:
#   <command> <input-file>  ->  writes <input-file>.restored.jpg
#
# Author: Taleh Malikov
##

import sys

import cv2
import numpy as np

# Caps memory/CPU per job; larger scans are downscaled to this longest side.
MAX_SIDE = 3000
# If "damage" covers more than this, it's really texture - leave it alone.
MAX_DAMAGE_FRACTION = 0.05


def limit_size(image):
    """
    :param image: BGR image
    :return: the image, downscaled if its longest side exceeds MAX_SIDE
    """
    scale = MAX_SIDE / max(image.shape[:2])
    if scale >= 1:
        return image
    return cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)


def damage_mask(image):
    """
    Finds thin bright or dark marks that differ sharply from their
    surroundings, keeping only long shapes (scratches) or tiny ones (dust).
    :param image: BGR image
    :return: 8-bit mask, 255 where the image looks damaged
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    size = max(7, round(max(gray.shape) / 150) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    marks = cv2.max(
        cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, kernel),
        cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel),
    )
    threshold = max(45.0, float(marks.mean() + 4 * marks.std()))
    candidates = (marks > threshold).astype(np.uint8)

    count, labels, stats, _ = cv2.connectedComponentsWithStats(candidates, connectivity=8)
    min_length = max(gray.shape) / 12
    keep = np.zeros(count, dtype=bool)
    for i in range(1, count):
        width, height, area = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT], stats[i, cv2.CC_STAT_AREA]
        length = max(width, height)
        is_scratch = length >= min_length and area / length <= size
        is_dust = 3 <= area <= size * 2
        keep[i] = is_scratch or is_dust

    mask = keep[labels].astype(np.uint8) * 255
    return cv2.dilate(mask, np.ones((3, 3), np.uint8))


def correct_fading(image):
    """
    Stretches each colour channel to its own 0.5-99.5 percentile range,
    which removes a yellow/red cast and restores blacks and whites. Blended
    with the original so deliberate toning isn't wiped out completely.
    :param image: BGR image
    :return: corrected BGR image
    """
    channels = []
    for channel in cv2.split(image):
        low, high = np.percentile(channel, (0.5, 99.5))
        if high - low < 10:
            channels.append(channel)
            continue
        stretched = (channel.astype(np.float32) - low) * 255 / (high - low)
        channels.append(np.clip(stretched, 0, 255).astype(np.uint8))
    return cv2.addWeighted(cv2.merge(channels), 0.85, image, 0.15, 0)


def improve_contrast(image):
    """
    :param image: BGR image
    :return: the image with gentler local contrast boost and light sharpening
    """
    lightness, a, b = cv2.split(cv2.cvtColor(image, cv2.COLOR_BGR2LAB))
    lightness = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8)).apply(lightness)
    image = cv2.cvtColor(cv2.merge((lightness, a, b)), cv2.COLOR_LAB2BGR)
    return cv2.addWeighted(image, 1.4, cv2.GaussianBlur(image, (0, 0), 1.5), -0.4, 0)


def restore(image):
    """
    :param image: BGR image of the old photo
    :return: restored BGR image
    """
    image = limit_size(image)

    mask = damage_mask(image)
    fraction = float((mask > 0).mean())
    if 0 < fraction <= MAX_DAMAGE_FRACTION:
        image = cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)
        print(f"repaired marks covering {fraction:.2%} of the photo")
    else:
        print(f"no repair (marks cover {fraction:.2%})")

    image = cv2.fastNlMeansDenoisingColored(image, None, 4, 4, 7, 15)
    print("removed noise")
    image = correct_fading(image)
    print("corrected fading")
    image = improve_contrast(image)
    print("improved contrast")
    return image


def main():
    if len(sys.argv) != 2:
        print("usage: restore.py <input-file>", file=sys.stderr)
        sys.exit(2)

    input_path = sys.argv[1]
    image = cv2.imread(input_path, cv2.IMREAD_COLOR)
    if image is None:
        print("not a readable image", file=sys.stderr)
        sys.exit(1)
    print(f"loaded photo, {image.shape[1]}x{image.shape[0]}")

    output_path = f"{input_path}.restored.jpg"
    if not cv2.imwrite(output_path, restore(image), [cv2.IMWRITE_JPEG_QUALITY, 92]):
        print("could not write result", file=sys.stderr)
        sys.exit(1)
    print("saved restored photo")


if __name__ == "__main__":
    main()
