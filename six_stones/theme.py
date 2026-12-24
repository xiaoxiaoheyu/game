from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Theme:
    board_color: str = "#f6cc8f"
    board_alt_color: str = "#ae5e48"
    grass_highlight_color: str = "#ffecad"
    line_color: str = "#a46e51"
    black_color: str = "#292b32"
    white_color: str = "#fffaf1"
    background_color: str = "#15162e"
    panel_color: str = "#24223e"
    text_color: str = "#fff2cf"
    accent_color: str = "#ffbf69"
    secondary_color: str = "#ee927c"
    muted_text_color: str = "#c9bfd9"
    shadow_color: str = "#403558"
    success_color: str = "#88e0c2"
    black_image: str = "assets/cat-stone.png"
    white_image: str = "assets/dog-stone.png"
    board_image: str = "assets/maple.png"

    @classmethod
    def load(cls, path: str | Path) -> "Theme":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        known = {key: value for key, value in data.items() if key in cls.__dataclass_fields__}
        return cls(**known)
