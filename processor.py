"""Image processing utilities for Cartoon Image Generator 3D.

This module keeps OpenCV logic separate from Flask/Tkinter UI code.
It supports multiple cartoon styles and returns useful quality metrics.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Tuple
import time

import cv2
import numpy as np


@dataclass
class ProcessMetrics:
    width: int
    height: int
    style: str
    strength: int
    edge_strength: int
    colors: int
    processing_ms: float
    brightness: float
    contrast: float
    sharpness: float

    def to_dict(self) -> Dict[str, float | int | str]:
        return asdict(self)


ALLOWED_STYLES = {
    "classic": "Classic Cartoon",
    "comic": "Comic Book",
    "smooth": "Smooth 3D Toon",
    "sketch": "Pencil Sketch",
    "watercolor": "Watercolor Toon",
    "poster": "Poster Pop",
}


def load_image(path: str | Path) -> np.ndarray:
    """Load an image safely with OpenCV."""
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not read image. Please upload a PNG, JPG, JPEG, WEBP, or BMP file.")
    return image


def resize_for_processing(image: np.ndarray, max_side: int = 1600) -> np.ndarray:
    """Limit image size for fast processing while preserving aspect ratio."""
    h, w = image.shape[:2]
    longest = max(h, w)
    if longest <= max_side:
        return image
    scale = max_side / float(longest)
    new_w = int(w * scale)
    new_h = int(h * scale)
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)


def adjust_strength(value: str | int | float, default: int, minimum: int, maximum: int) -> int:
    try:
        value_int = int(float(value))
    except (TypeError, ValueError):
        value_int = default
    return max(minimum, min(maximum, value_int))


def edge_mask(image: np.ndarray, edge_strength: int = 7) -> np.ndarray:
    """Create clean black edge mask using adaptive thresholding."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur_size = edge_strength if edge_strength % 2 == 1 else edge_strength + 1
    blur_size = max(3, min(15, blur_size))
    blurred = cv2.medianBlur(gray, blur_size)
    block_size = 9 + (edge_strength // 2) * 2
    block_size = max(9, min(31, block_size | 1))
    edges = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_MEAN_C,
        cv2.THRESH_BINARY,
        block_size,
        6,
    )
    return edges


def bilateral_smooth(image: np.ndarray, strength: int = 7) -> np.ndarray:
    """Apply repeated bilateral filters for cartoon-like smooth regions."""
    strength = max(1, min(10, strength))
    smooth = image.copy()
    rounds = max(1, strength // 2)
    diameter = 5 + 2 * min(strength, 8)
    sigma_color = 30 + strength * 12
    sigma_space = 30 + strength * 10
    for _ in range(rounds):
        smooth = cv2.bilateralFilter(smooth, diameter, sigma_color, sigma_space)
    return smooth


def color_quantization(image: np.ndarray, colors: int = 12) -> np.ndarray:
    """Reduce colors using k-means for poster/cartoon effect."""
    colors = max(4, min(32, int(colors)))
    small = image
    h, w = image.shape[:2]
    scale = 1.0
    if h * w > 700_000:
        scale = (700_000 / float(h * w)) ** 0.5
        small = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

    data = np.float32(small).reshape((-1, 3))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 16, 1.0)
    _compactness, labels, centers = cv2.kmeans(
        data,
        colors,
        None,
        criteria,
        2,
        cv2.KMEANS_PP_CENTERS,
    )
    centers = np.uint8(centers)
    result = centers[labels.flatten()].reshape(small.shape)
    if scale != 1.0:
        result = cv2.resize(result, (w, h), interpolation=cv2.INTER_NEAREST)
    return result


def enhance_3d_toon(image: np.ndarray) -> np.ndarray:
    """Add gentle depth/highlight shading for a 3D toon look."""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    l = clahe.apply(l)
    enhanced = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)

    gray = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)
    grad_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    shade = cv2.normalize(grad_x * -0.35 + grad_y * -0.15, None, 0, 40, cv2.NORM_MINMAX)
    shade = np.uint8(shade)
    shade_bgr = cv2.merge([shade, shade, shade])
    return cv2.addWeighted(enhanced, 1.0, shade_bgr, 0.35, 0)


def classic_cartoon(image: np.ndarray, strength: int, edge_strength: int, colors: int) -> np.ndarray:
    smooth = bilateral_smooth(image, strength)
    quant = color_quantization(smooth, colors)
    edges = edge_mask(image, edge_strength)
    return cv2.bitwise_and(quant, quant, mask=edges)


def comic_book(image: np.ndarray, strength: int, edge_strength: int, colors: int) -> np.ndarray:
    cartoon = classic_cartoon(image, strength, edge_strength + 2, max(6, colors - 2))
    hsv = cv2.cvtColor(cartoon, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    s = cv2.add(s, 28)
    v = cv2.add(v, 12)
    vivid = cv2.cvtColor(cv2.merge([h, s, v]), cv2.COLOR_HSV2BGR)
    edges = cv2.Canny(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), 80, 160)
    edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)
    vivid[edges > 0] = (20, 20, 20)
    return vivid


def smooth_3d_toon(image: np.ndarray, strength: int, edge_strength: int, colors: int) -> np.ndarray:
    smooth = bilateral_smooth(image, strength + 2)
    quant = color_quantization(smooth, colors + 2)
    depth = enhance_3d_toon(quant)
    edges = edge_mask(image, max(3, edge_strength - 1))
    return cv2.bitwise_and(depth, depth, mask=edges)


def pencil_sketch(image: np.ndarray, strength: int, edge_strength: int, colors: int) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    inv = 255 - gray
    blur = cv2.GaussianBlur(inv, (0, 0), sigmaX=6 + strength)
    sketch = cv2.divide(gray, 255 - blur, scale=256)
    sketch = cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)
    return cv2.detailEnhance(sketch, sigma_s=8, sigma_r=0.12)


def watercolor_toon(image: np.ndarray, strength: int, edge_strength: int, colors: int) -> np.ndarray:
    water = cv2.stylization(image, sigma_s=70 + strength * 5, sigma_r=0.25)
    edges = edge_mask(image, edge_strength)
    return cv2.bitwise_and(water, water, mask=edges)


def poster_pop(image: np.ndarray, strength: int, edge_strength: int, colors: int) -> np.ndarray:
    quant = color_quantization(image, max(4, colors - 4))
    quant = cv2.convertScaleAbs(quant, alpha=1.12, beta=10)
    edges = cv2.Canny(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), 60, 140)
    edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)
    quant[edges > 0] = (0, 0, 0)
    return quant


def calculate_metrics(image: np.ndarray, output: np.ndarray, style: str, strength: int, edge_strength: int, colors: int, elapsed_ms: float) -> ProcessMetrics:
    h, w = output.shape[:2]
    gray = cv2.cvtColor(output, cv2.COLOR_BGR2GRAY)
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    return ProcessMetrics(
        width=w,
        height=h,
        style=style,
        strength=strength,
        edge_strength=edge_strength,
        colors=colors,
        processing_ms=round(elapsed_ms, 2),
        brightness=round(brightness, 2),
        contrast=round(contrast, 2),
        sharpness=round(sharpness, 2),
    )


def process_image(
    input_path: str | Path,
    output_path: str | Path,
    style: str = "classic",
    strength: int = 7,
    edge_strength: int = 7,
    colors: int = 12,
) -> Tuple[str, ProcessMetrics]:
    """Process uploaded image and write cartoonized output."""
    style = style if style in ALLOWED_STYLES else "classic"
    strength = adjust_strength(strength, 7, 1, 10)
    edge_strength = adjust_strength(edge_strength, 7, 3, 15)
    colors = adjust_strength(colors, 12, 4, 32)

    start = time.perf_counter()
    image = load_image(input_path)
    image = resize_for_processing(image)

    if style == "classic":
        output = classic_cartoon(image, strength, edge_strength, colors)
    elif style == "comic":
        output = comic_book(image, strength, edge_strength, colors)
    elif style == "smooth":
        output = smooth_3d_toon(image, strength, edge_strength, colors)
    elif style == "sketch":
        output = pencil_sketch(image, strength, edge_strength, colors)
    elif style == "watercolor":
        output = watercolor_toon(image, strength, edge_strength, colors)
    elif style == "poster":
        output = poster_pop(image, strength, edge_strength, colors)
    else:
        output = classic_cartoon(image, strength, edge_strength, colors)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ok = cv2.imwrite(str(output_path), output)
    if not ok:
        raise ValueError("Could not save processed output image.")

    elapsed_ms = (time.perf_counter() - start) * 1000
    metrics = calculate_metrics(image, output, style, strength, edge_strength, colors, elapsed_ms)
    return str(output_path), metrics
