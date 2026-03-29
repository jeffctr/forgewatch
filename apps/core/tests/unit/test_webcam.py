from io import BytesIO

import pytest
from PIL import Image

from forgewatch_core.integrations.moonraker.webcam import fetch_snapshot


def _jpeg_bytes(left_rgb: tuple[int, int, int], right_rgb: tuple[int, int, int]) -> bytes:
    image = Image.new("RGB", (2, 1))
    image.putpixel((0, 0), left_rgb)
    image.putpixel((1, 0), right_rgb)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


@pytest.mark.asyncio
async def test_fetch_snapshot_applies_moonraker_rotation_metadata(httpx_mock) -> None:
    source_bytes = _jpeg_bytes((255, 0, 0), (0, 0, 255))
    httpx_mock.add_response(
        url="http://printer.local/server/webcams/list",
        json={
            "result": {
                "webcams": [
                    {
                        "snapshot_url": "http://printer.local/webcam/snapshot",
                        "rotation": 180,
                    }
                ]
            }
        },
    )
    httpx_mock.add_response(
        url="http://printer.local/webcam/snapshot",
        content=source_bytes,
        headers={"Content-Type": "image/png"},
    )

    result = await fetch_snapshot(
        snapshot_url="http://printer.local/webcam/snapshot",
        moonraker_url="ws://printer.local/websocket",
    )

    assert result is not None
    with Image.open(BytesIO(result)) as image:
        assert image.getpixel((0, 0)) == (0, 0, 255)
        assert image.getpixel((1, 0)) == (255, 0, 0)
