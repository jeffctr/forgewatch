"""Fetch webcam snapshot from Moonraker or a direct snapshot URL."""

from dataclasses import dataclass
from io import BytesIO
from typing import Optional
from urllib.parse import urljoin

import httpx
import structlog
from PIL import Image, ImageOps

log = structlog.get_logger(__name__)


@dataclass
class WebcamSnapshotConfig:
    snapshot_url: str
    rotation: int = 0
    flip_horizontal: bool = False
    flip_vertical: bool = False


def _http_url(moonraker_url: str) -> str:
    return (
        moonraker_url.replace("wss://", "https://")
        .replace("ws://", "http://")
        .replace("/websocket", "")
        .rstrip("/")
    )


async def fetch_snapshot(
    snapshot_url: Optional[str],
    moonraker_url: Optional[str] = None,
    api_token: Optional[str] = None,
    timeout: float = 5.0,
) -> Optional[bytes]:
    """
    Fetch a JPEG snapshot. Uses snapshot_url directly if provided,
    otherwise queries Moonraker's webcam list to discover one.
    Returns raw bytes or None on failure.
    """
    headers = {"X-Api-Key": api_token} if api_token else {}

    webcam_config: Optional[WebcamSnapshotConfig] = None
    if moonraker_url:
        webcam_config = await _discover_webcam_config(
            moonraker_url, headers, preferred_snapshot_url=snapshot_url
        )

    url = snapshot_url or (webcam_config.snapshot_url if webcam_config else None)

    if not url:
        log.warning("No snapshot URL available")
        return None

    try:
        async with httpx.AsyncClient(headers=headers, timeout=timeout) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            image = resp.content
            if webcam_config:
                image = _apply_image_transformations(
                    image,
                    rotation=webcam_config.rotation,
                    flip_horizontal=webcam_config.flip_horizontal,
                    flip_vertical=webcam_config.flip_vertical,
                )
            return image
    except Exception as exc:
        log.warning("Failed to fetch snapshot", url=url, error=str(exc))
        return None


async def _discover_webcam_config(
    moonraker_url: str,
    headers: dict,
    preferred_snapshot_url: Optional[str] = None,
) -> Optional[WebcamSnapshotConfig]:
    """Query Moonraker for webcam metadata including snapshot URL and image transforms."""
    base = _http_url(moonraker_url)
    try:
        async with httpx.AsyncClient(headers=headers, timeout=5.0) as client:
            resp = await client.get(f"{base}/server/webcams/list")
            resp.raise_for_status()
            webcams = resp.json().get("result", {}).get("webcams", [])
            if not webcams:
                return None

            webcam = _select_webcam(base, webcams, preferred_snapshot_url)
            snapshot_url = _resolve_snapshot_url(base, webcam.get("snapshot_url"))
            if not snapshot_url:
                return None

            return WebcamSnapshotConfig(
                snapshot_url=snapshot_url,
                rotation=_normalize_rotation(webcam.get("rotation")),
                flip_horizontal=bool(webcam.get("flip_horizontal", False)),
                flip_vertical=bool(webcam.get("flip_vertical", False)),
            )
    except Exception as exc:
        log.warning("Failed to discover webcam", error=str(exc))
    return None


def _select_webcam(
    base_url: str, webcams: list[dict], preferred_snapshot_url: Optional[str]
) -> dict:
    if preferred_snapshot_url:
        preferred = _resolve_snapshot_url(base_url, preferred_snapshot_url)
        for webcam in webcams:
            if _resolve_snapshot_url(base_url, webcam.get("snapshot_url")) == preferred:
                return webcam
    return webcams[0]


def _resolve_snapshot_url(base_url: str, snapshot_url: Optional[str]) -> Optional[str]:
    if not snapshot_url:
        return None
    return urljoin(f"{base_url}/", snapshot_url)


def _normalize_rotation(rotation: object) -> int:
    try:
        return int(rotation or 0) % 360
    except (TypeError, ValueError):
        return 0


def _apply_image_transformations(
    image_bytes: bytes,
    rotation: int = 0,
    flip_horizontal: bool = False,
    flip_vertical: bool = False,
) -> bytes:
    if rotation == 0 and not flip_horizontal and not flip_vertical:
        return image_bytes

    with Image.open(BytesIO(image_bytes)) as image:
        transformed = image.copy()
        if flip_horizontal:
            transformed = ImageOps.mirror(transformed)
        if flip_vertical:
            transformed = ImageOps.flip(transformed)
        if rotation:
            transformed = transformed.rotate(-rotation, expand=True)

        output = BytesIO()
        output_format = image.format or "JPEG"
        save_kwargs = {}
        if output_format.upper() == "JPEG":
            transformed = transformed.convert("RGB")
        elif "transparency" in transformed.info:
            save_kwargs["transparency"] = transformed.info["transparency"]
        transformed.save(output, format=output_format, **save_kwargs)
        return output.getvalue()
