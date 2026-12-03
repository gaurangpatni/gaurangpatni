"""Colour themes shared by every generated image (banner, cards, dashboard).

Choose one in profile.json -> "theme":
  "auto"        dark image for dark-mode viewers, light image for light-mode viewers (default)
  "tokyonight", "synthwave", "radical", "dracula", "nord", "github"
                the same themed look for everyone

Each palette has the same keys, so any image works with any theme.
"""

from __future__ import annotations

FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'Cascadia Code', 'SFMono-Regular', Consolas, 'Liberation Mono', monospace"

PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "bg1": "#0B1220", "bg2": "#0F2A4A", "card": "#111C2E", "stroke": "#24486F", "grid": "#1E3A5F",
        "text": "#F5F8FF", "muted": "#9FB3C8", "accent": "#2F9BFF", "accent2": "#22D3EE", "accent3": "#A78BFA",
        "ok": "#3FB950", "bad": "#F85149", "warn": "#D29922", "none": "#6E7F94",
        "heat0": "#16233A", "heat1": "#0E4429", "heat2": "#006D32", "heat3": "#26A641", "heat4": "#39D353",
    },
    "light": {
        "bg1": "#F4F8FF", "bg2": "#DCEBFF", "card": "#FFFFFF", "stroke": "#9CC3EE", "grid": "#C4D9F2",
        "text": "#0B1F33", "muted": "#47607A", "accent": "#0A66C2", "accent2": "#0891B2", "accent3": "#7C3AED",
        "ok": "#1A7F37", "bad": "#CF222E", "warn": "#9A6700", "none": "#6E7781",
        "heat0": "#EBEFF5", "heat1": "#9BE9A8", "heat2": "#40C463", "heat3": "#30A14E", "heat4": "#216E39",
    },
    "github": {
        "bg1": "#0D1117", "bg2": "#161B22", "card": "#161B22", "stroke": "#30363D", "grid": "#21262D",
        "text": "#E6EDF3", "muted": "#7D8590", "accent": "#2F81F7", "accent2": "#3FB950", "accent3": "#A371F7",
        "ok": "#3FB950", "bad": "#F85149", "warn": "#D29922", "none": "#6E7681",
        "heat0": "#161B22", "heat1": "#0E4429", "heat2": "#006D32", "heat3": "#26A641", "heat4": "#39D353",
    },
    "tokyonight": {
        "bg1": "#1A1B27", "bg2": "#24283B", "card": "#1F2335", "stroke": "#3B4261", "grid": "#292E42",
        "text": "#C0CAF5", "muted": "#7A88CF", "accent": "#7AA2F7", "accent2": "#7DCFFF", "accent3": "#BB9AF7",
        "ok": "#9ECE6A", "bad": "#F7768E", "warn": "#E0AF68", "none": "#565F89",
        "heat0": "#24283B", "heat1": "#2F3F6B", "heat2": "#3D59A1", "heat3": "#5A7FD8", "heat4": "#7AA2F7",
    },
    "synthwave": {
        "bg1": "#2B213A", "bg2": "#3B2A52", "card": "#33264A", "stroke": "#5A4380", "grid": "#43325F",
        "text": "#F3F0FF", "muted": "#B9A9D9", "accent": "#F92AAD", "accent2": "#FE9E1B", "accent3": "#72F1B8",
        "ok": "#72F1B8", "bad": "#FE4450", "warn": "#FEDE5D", "none": "#8A7AAE",
        "heat0": "#3B2A52", "heat1": "#6A2A6E", "heat2": "#A2287E", "heat3": "#D42A95", "heat4": "#F92AAD",
    },
    "radical": {
        "bg1": "#141321", "bg2": "#1F1D33", "card": "#1B1A2E", "stroke": "#3A3760", "grid": "#26243F",
        "text": "#A9FEF7", "muted": "#7F8FB8", "accent": "#FE428E", "accent2": "#F8D847", "accent3": "#A9FEF7",
        "ok": "#5AF78E", "bad": "#FE428E", "warn": "#F8D847", "none": "#6B6F99",
        "heat0": "#1F1D33", "heat1": "#4B1F4F", "heat2": "#8A2462", "heat3": "#C83377", "heat4": "#FE428E",
    },
    "dracula": {
        "bg1": "#282A36", "bg2": "#343746", "card": "#2F3140", "stroke": "#4C4F69", "grid": "#3A3C4E",
        "text": "#F8F8F2", "muted": "#A3A8C3", "accent": "#BD93F9", "accent2": "#FF79C6", "accent3": "#8BE9FD",
        "ok": "#50FA7B", "bad": "#FF5555", "warn": "#F1FA8C", "none": "#6272A4",
        "heat0": "#343746", "heat1": "#4B3F72", "heat2": "#6C55A8", "heat3": "#9474D6", "heat4": "#BD93F9",
    },
    "nord": {
        "bg1": "#2E3440", "bg2": "#3B4252", "card": "#353C4A", "stroke": "#4C566A", "grid": "#434C5E",
        "text": "#ECEFF4", "muted": "#A9B4C6", "accent": "#88C0D0", "accent2": "#81A1C1", "accent3": "#B48EAD",
        "ok": "#A3BE8C", "bad": "#BF616A", "warn": "#EBCB8B", "none": "#7B88A1",
        "heat0": "#3B4252", "heat1": "#3E5A6B", "heat2": "#4F7A8C", "heat3": "#6A9DAF", "heat4": "#88C0D0",
    },
}

THEME_NAMES = [n for n in PALETTES if n not in ("dark", "light")]


def variants(theme: str) -> dict[str, dict[str, str]]:
    """Return {"dark": palette, "light": palette} for the chosen theme.

    The README always loads a -dark and a -light file. With "auto" they differ;
    with a named theme both files get the same palette.
    """
    if theme in (None, "", "auto"):
        return {"dark": PALETTES["dark"], "light": PALETTES["light"]}
    if theme not in PALETTES:
        raise SystemExit(f"Unknown theme '{theme}'. Use auto or one of: {', '.join(THEME_NAMES)}")
    return {"dark": PALETTES[theme], "light": PALETTES[theme]}
