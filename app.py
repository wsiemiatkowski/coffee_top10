import re
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- config
TITLE = "Otters' favorite coffees 2026"
YEAR = 2026
TOP_N = 10
MAX_NAME = 50      # coffee name
MAX_META = 30      # varietal / processing
MAX_COMMENT = 100  # comment

# Palette: white + blue + green
BG = "#FFFFFF"
INK = "#1B2B38"
MUTED = "#6A7A86"
BLUE = "#2F6FA3"
GREEN = "#3E9B7A"
LINE = "#E2EBEF"

# Fonts: first looks in ./fonts, then in system font folders (works on
# Windows, macOS and Linux), finally falls back to Pillow's built-in font.
FONT_DIR = Path(__file__).parent / "fonts"
SERIF = ("Georgia.ttf", "georgia.ttf", "DejaVuSerif.ttf", "LiberationSerif-Regular.ttf")
SANS = ("Arial.ttf", "arial.ttf", "Helvetica.ttc", "DejaVuSans.ttf", "LiberationSans-Regular.ttf")

CSS = f"""
<style>
    #MainMenu, footer, header[data-testid="stToolbar"] {{visibility: hidden;}}
    .block-container {{max-width: 760px; padding-top: 3rem;}}
    h1 {{font-weight: 500; letter-spacing: .02em;}}
    .num {{color: {GREEN}; font-size: 1.3rem; text-align: center;}}
    .sep {{border: 0; border-top: 1px solid {LINE}; margin: .5rem 0 1rem;}}
    div[data-testid="stForm"] {{border: 1px solid {LINE}; border-radius: 12px; padding: 1.5rem;}}
</style>
"""


# ---------------------------------------------------------------- image
@lru_cache(maxsize=None)
def load_font(candidates, size):
    for name in candidates:
        for ref in (FONT_DIR / name, name):
            try:
                return ImageFont.truetype(str(ref), size)
            except OSError:
                continue
    return ImageFont.load_default(size)


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def fit(draw, text, font, max_width):
    """Trim text with an ellipsis so it fits in max_width."""
    if draw.textlength(text, font=font) <= max_width:
        return text
    while text and draw.textlength(text + "…", font=font) > max_width:
        text = text[:-1]
    return text.rstrip() + "…"


def wrap(draw, text, font, max_width, max_lines=2):
    lines, cur = [], ""
    for word in text.split():
        test = f"{cur} {word}".strip()
        if draw.textlength(test, font=font) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = fit(draw, lines[-1] + " …", font, max_width)
    return [fit(draw, line, font, max_width) for line in lines]


def spaced(draw, xy, text, font, fill, spacing=5):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + spacing


def render_card(name, entries):
    """entries: list of (coffee, varietal, processing, comment). Returns PNG bytes."""
    W, margin = 1080, 90
    y0, row_h, footer_h = 270, 126, 90
    H = y0 + len(entries) * row_h + footer_h

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    f_eyebrow = load_font(SANS, 22)
    f_title = load_font(SERIF, 66)
    f_num = load_font(SERIF, 40)
    f_coffee = load_font(SERIF, 30)
    f_meta = load_font(SANS, 19)
    f_comment = load_font(SANS, 19)
    f_footer = load_font(SANS, 18)

    # top accent bar: blue -> green
    for x in range(W):
        d.line((x, 0, x, 13), fill=mix(BLUE, GREEN, x / (W - 1)))

    # header
    spaced(d, (margin, 80), f"COFFEE  ·  {YEAR}", f_eyebrow, BLUE)
    d.text((margin, 118), f"{name}'s Top {TOP_N}", font=f_title, fill=INK)
    d.line((margin, 230, margin + 40, 230), fill=BLUE, width=3)
    d.line((margin + 40, 230, margin + 80, 230), fill=GREEN, width=3)

    # rows
    text_x = margin + 90
    text_w = W - margin - text_x

    for i, (coffee, varietal, processing, comment) in enumerate(entries):
        top = y0 + i * row_h
        coffee = fit(d, coffee, f_coffee, text_w)
        meta = "  ·  ".join(p for p in (varietal, processing) if p)
        meta = fit(d, meta, f_meta, text_w) if meta else ""
        lines = wrap(d, comment, f_comment, text_w) if comment else []

        block_h = 38 + (26 if meta else 0) + len(lines) * 22
        y = top + (row_h - 6 - block_h) // 2 + 2

        d.text((margin, y + 4), f"{i + 1:02d}", font=f_num, fill=GREEN)
        d.text((text_x, y), coffee, font=f_coffee, fill=INK)
        y += 38
        if meta:
            d.text((text_x, y), meta, font=f_meta, fill=BLUE)
            y += 26
        for line in lines:
            d.text((text_x, y), line, font=f_comment, fill=MUTED)
            y += 22

        if i < len(entries) - 1:
            d.line((text_x, top + row_h - 3, W - margin, top + row_h - 3), fill=LINE, width=1)

    # footer
    footer = TITLE.upper()
    fw = sum(d.textlength(c, font=f_footer) + 4 for c in footer) - 4
    spaced(d, ((W - fw) / 2, H - 50), footer, f_footer, BLUE, spacing=4)

    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------- app
def main():
    st.set_page_config(page_title=TITLE, page_icon="☕", layout="centered")
    st.markdown(CSS, unsafe_allow_html=True)

    st.title(TITLE)
    st.caption(
        f"Greetings, fellow otters and NPR lovers. List your {TOP_N} favourite "
        f"coffees of {YEAR}, add varietal, processing and a few words about each, "
        f"then download your card."
    )

    with st.form("top10"):
        name = st.text_input("Your name", max_chars=30)
        st.write("")
        entries = []
        for i in range(1, TOP_N + 1):
            c0, c1, c2, c3 = st.columns([0.6, 4, 3, 3], vertical_alignment="center")
            c0.markdown(f'<div class="num">{i:02d}</div>', unsafe_allow_html=True)
            coffee = c1.text_input(
                f"Coffee #{i}", key=f"coffee_{i}", max_chars=MAX_NAME,
                placeholder="Coffee", label_visibility="collapsed",
            )
            varietal = c2.text_input(
                f"Varietal #{i}", key=f"varietal_{i}", max_chars=MAX_META,
                placeholder="Varietal", label_visibility="collapsed",
            )
            processing = c3.text_input(
                f"Processing #{i}", key=f"processing_{i}", max_chars=MAX_META,
                placeholder="Processing", label_visibility="collapsed",
            )
            _, c4 = st.columns([0.6, 10])
            comment = c4.text_input(
                f"Comment #{i}", key=f"comment_{i}", max_chars=MAX_COMMENT,
                placeholder="A few words (optional)", label_visibility="collapsed",
            )
            entries.append((coffee.strip(), varietal.strip(), processing.strip(), comment.strip()))
            if i < TOP_N:
                st.markdown('<hr class="sep">', unsafe_allow_html=True)
        submitted = st.form_submit_button("Create my card", type="primary")

    if submitted:
        missing = [str(i) for i, e in enumerate(entries, 1) if not e[0]]
        if not name.strip():
            st.error("Please enter your name.")
        elif missing:
            st.error(f"Please fill in all {TOP_N} coffee names (missing: #{', #'.join(missing)}).")
        else:
            st.session_state["card"] = render_card(name.strip(), entries)
            st.session_state["card_name"] = name.strip()

    card = st.session_state.get("card")
    if card:
        st.image(card, use_container_width=True)
        safe = re.sub(r"[^\w\-]+", "_", st.session_state["card_name"]).strip("_") or "my"
        st.download_button(
            "Download card (PNG)",
            data=card,
            file_name=f"{safe}_coffee_top10_{YEAR}.png",
            mime="image/png",
        )


if __name__ == "__main__":
    main()
