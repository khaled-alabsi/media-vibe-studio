"""Draw a screen the program makes itself, with no image model: an ad, a shop's web page, a chat on a phone, a
receipt or a sign-up form, each with the words the worker gives and pictures from the libraries.

A look such as `screen:ad {"headline": ...}` names the kind and its words; plain words (`screen:online shoe shop`)
make a shop page whose tiles the library's objects fill. Things that are words in real life (an advert, a web shop, a
text message, a bill) were shown as a bare icon ("AD"); drawn here, they say each video's own words.
"""

from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

import jsonschema
from PIL import Image, ImageDraw, ImageFont

import config
from models.validation_report import ValidationReport

SCREEN_DIR = config.PLAYBOOK_ROOT / ".cache" / "screens"        # one drawn PNG per distinct screen
FONT_DIR = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "fonts"
DRAW_VERSION = 6                                           # raise it whenever a drawing changes
SCREEN_KINDS = ("ad", "shop", "chat", "receipt", "signup")
MIN_FONT_PX = 12                                            # a text is made smaller down to this to fit its place
# the words a screen prints that no worker writes, in the video's language: round 9's German bill said "TOTAL"
SCREEN_WORDS_DICT = {
    "en": {"total": "TOTAL", "add_to_cart": "Add to cart", "chat": "Chat"},
    "de": {"total": "SUMME", "add_to_cart": "In den Warenkorb", "chat": "Chat"},
    "tr": {"total": "TOPLAM", "add_to_cart": "Sepete ekle", "chat": "Sohbet"},
    "ar": {"total": "المجموع", "add_to_cart": "أضف إلى السلة", "chat": "محادثة"},
}
# a picture on a screen is one of the libraries' looks; an icon is an SVG Pillow cannot draw, and a screen in a screen
# has no use
PICTURE_PATTERN = r"^(object|photo|person|make|resource):\S"
# words of a plain-words screen that say it is a shop page, never what the shop sells
SHOP_WORDS = frozenset({"online", "web", "website", "site", "page", "shop", "shops", "store", "stores", "webshop",
                        "e", "commerce", "ecommerce", "a", "an", "the", "of", "for", "with"})
MAX_PLAIN_TILES = 3
# words that ask a photo search for a sign-up or log-in screen: both a form's word and a screen's word, so "a log in
# a river" or "a neon sign in Tokyo" still go to the search
FORM_WORDS = re.compile(r"\b(sign[- ]?up|sign[- ]?in|log[- ]?in|log[- ]?on|register|registration|password|username)\b")
SCREEN_THING_WORDS = re.compile(r"\b(screen|page|form|app|website|site|phone|smartphone|mobile|laptop|computer|"
                                r"browser|tablet)\b")

INK = (29, 29, 31, 255)
MUTED_INK = (99, 99, 105, 255)
PAPER = (255, 255, 255, 255)
PAGE_GREY = (243, 244, 246, 255)
LINE_GREY = (209, 213, 219, 255)
FRAME_BLACK = (24, 24, 27, 255)
BUTTON_BLUE = (37, 99, 235, 255)
BUBBLE_GREY = (229, 231, 235, 255)
OFFER_RED = (220, 38, 38, 255)
AD_BACKGROUND = (255, 196, 61, 255)
AD_BAND = (255, 140, 66, 255)
RECEIPT_PAPER = (255, 253, 246, 255)
WINDOW_DOT_COLOURS = ((239, 68, 68, 255), (245, 158, 11, 255), (34, 197, 94, 255))


def _build_text_schema(max_length: int) -> dict:
    return {"type": "string", "minLength": 1, "maxLength": max_length}


PICTURE_SCHEMA = {"type": "string", "pattern": PICTURE_PATTERN, "maxLength": 80}
SCREEN_SCHEMAS = {
    "ad": {"type": "object", "additionalProperties": False, "required": ["headline", "picture", "button"],
           "properties": {"brand": _build_text_schema(24), "headline": _build_text_schema(40),
                          "picture": PICTURE_SCHEMA, "offer": _build_text_schema(30),
                          "button": _build_text_schema(20)}},
    "shop": {"type": "object", "additionalProperties": False, "required": ["title", "tiles"],
             "properties": {"title": _build_text_schema(30), "address": _build_text_schema(40),
                            "device": {"enum": ["browser", "phone"]}, "button": _build_text_schema(20),
                            "tiles": {"type": "array", "minItems": 1, "maxItems": 4,
                                      "items": {"type": "object", "additionalProperties": False,
                                                "required": ["picture", "label"],
                                                "properties": {"picture": PICTURE_SCHEMA,
                                                               "label": _build_text_schema(20),
                                                               "price": _build_text_schema(12)}}}}},
    "chat": {"type": "object", "additionalProperties": False, "required": ["messages"],
             "properties": {"title": _build_text_schema(24),
                            "messages": {"type": "array", "minItems": 1, "maxItems": 6,
                                         "items": {"type": "object", "additionalProperties": False,
                                                   "required": ["from", "text"],
                                                   "properties": {"from": {"enum": ["me", "them"]},
                                                                  "text": _build_text_schema(60)}}}}},
    "receipt": {"type": "object", "additionalProperties": False, "required": ["title", "lines", "total"],
                "properties": {"title": _build_text_schema(28), "total": _build_text_schema(12),
                               "note": _build_text_schema(30),
                               "lines": {"type": "array", "minItems": 1, "maxItems": 8,
                                         "items": {"type": "object", "additionalProperties": False,
                                                   "required": ["item", "amount"],
                                                   "properties": {"item": _build_text_schema(24),
                                                                  "amount": _build_text_schema(12)}}}}},
    # a sign-up or log-in form on a phone: round 11's photo search for a sign-up screen found an old menu phone and a
    # puzzle page, while the form is words the worker can give
    "signup": {"type": "object", "additionalProperties": False, "required": ["title", "fields", "button"],
               "properties": {"title": _build_text_schema(28), "button": _build_text_schema(20),
                              "fields": {"type": "array", "minItems": 1, "maxItems": 4,
                                         "items": {"type": "object", "additionalProperties": False,
                                                   "required": ["label", "value"],
                                                   "properties": {"label": _build_text_schema(20),
                                                                  "value": _build_text_schema(28)}}}}},
}
SIGNUP_SYNTAX = ('screen:signup {"title": "Create account", "fields": [{"label": "Username", "value": "anna_92"}, '
                 '{"label": "Password", "value": "••••••••"}], "button": "Sign up"}')
# the syntax of every kind, as a finding's fix and the catalogue teach it
SCREEN_SYNTAX = (
    'screen:ad {"brand": "Stride", "headline": "Run lighter", "picture": "object:running shoe", '
    '"offer": "-20% this week", "button": "Shop now"}; '
    'screen:shop {"title": "Stride shoes", "address": "stride-shoes.com", "device": "browser", '
    '"tiles": [{"picture": "object:running shoe", "label": "Trail runner", "price": "59 EUR"}], '
    '"button": "Add to cart"}; '
    'screen:chat {"title": "Mia", "messages": [{"from": "them", "text": "Did it arrive?"}, '
    '{"from": "me", "text": "Yes, today!"}]}; '
    'screen:receipt {"title": "Corner Cafe", "lines": [{"item": "Coffee", "amount": "3.20"}], "total": "3.20", '
    f'"note": "Thank you"}}; {SIGNUP_SYNTAX}; '
    'or plain words for a shop page filled from the library: screen:online shoe shop')


@lru_cache(maxsize=256)
def _load_font(weight: str,
               size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / f"Inter-{weight}.ttf"), size)


def _find_fitting_font(text: str,
                       weight: str,
                       size: int,
                       width: float) -> ImageFont.FreeTypeFont:
    """Give me the font of `weight` at `size`, made smaller until `text` is no wider than `width`: round 9's
    28-character bill title, which the schema allows, was drawn cut at both sides."""

    while size > MIN_FONT_PX and _load_font(weight=weight, size=size).getlength(text) > width:
        size -= 1

    return _load_font(weight=weight, size=size)


def _wrap_text(text: str,
               font: ImageFont.FreeTypeFont,
               width: float) -> list[str]:
    """Give me `text` broken between words into lines no wider than `width`."""

    line_list: list[str] = []
    for word in text.split():
        if line_list and font.getlength(f"{line_list[-1]} {word}") <= width:
            line_list[-1] = f"{line_list[-1]} {word}"
        else:
            line_list.append(word)

    return line_list


def _draw_picture_contained(canvas: Image.Image,
                     picture_path: str,
                     box: tuple[int, int, int, int]) -> None:
    """Draw the picture as large as fits inside `box` (left, top, right, bottom), centred."""

    picture = Image.open(picture_path).convert("RGBA")
    picture = picture.crop(picture.getchannel("A").getbbox() or (0, 0, picture.width, picture.height))
    left, top, right, bottom = box
    # grown as well as shrunk: a 3D object's small file stood tiny in a large ad
    fit = min((right - left) / picture.width, (bottom - top) / picture.height)
    picture = picture.resize((max(1, round(picture.width * fit)), max(1, round(picture.height * fit))), Image.LANCZOS)
    x = left + (right - left - picture.width) // 2
    y = top + (bottom - top - picture.height) // 2
    canvas.alpha_composite(picture, dest=(x, y))


def _draw_centred_text(draw: ImageDraw.ImageDraw,
                       text: str,
                       font: ImageFont.FreeTypeFont,
                       centre: tuple[float, float],
                       fill: tuple[int, int, int, int]) -> None:
    draw.text(xy=centre, text=text, font=font, fill=fill, anchor="mm")


def _draw_button(draw: ImageDraw.ImageDraw,
                 text: str,
                 box: tuple[int, int, int, int],
                 font_size: int) -> None:
    left, top, right, bottom = box
    draw.rounded_rectangle(xy=box, radius=(bottom - top) // 2, fill=BUTTON_BLUE)
    font = _find_fitting_font(text=text, weight="Bold", size=font_size, width=right - left - (bottom - top))
    _draw_centred_text(draw=draw, text=text, font=font, centre=((left + right) / 2, (top + bottom) / 2), fill=PAPER)


def _draw_tile(canvas: Image.Image,
               tile: dict,
               picture_path: str,
               box: tuple[int, int, int, int],
               button: str | None) -> None:
    """One product tile: its picture, its name, its price and its button."""

    draw = ImageDraw.Draw(canvas)
    left, top, right, bottom = box
    draw.rounded_rectangle(xy=box, radius=22, fill=PAPER, outline=LINE_GREY, width=3)
    button_height = 64 if button else 0
    text_height = 50 + (40 if tile.get("price") else 0)
    picture_bottom = bottom - 24 - button_height - text_height - 16
    _draw_picture_contained(canvas=canvas, picture_path=picture_path, box=(left + 56, top + 44, right - 56, picture_bottom - 8))
    centre_x = (left + right) / 2
    text_width = right - left - 40
    label_font = _find_fitting_font(text=tile["label"], weight="SemiBold", size=32, width=text_width)
    _draw_centred_text(draw=draw, text=tile["label"], font=label_font, centre=(centre_x, picture_bottom + 34), fill=INK)
    if tile.get("price"):
        price_font = _find_fitting_font(text=tile["price"], weight="Bold", size=32, width=text_width)
        _draw_centred_text(draw=draw, text=tile["price"], font=price_font, centre=(centre_x, picture_bottom + 76),
                           fill=OFFER_RED)
    if button:
        _draw_button(draw=draw, text=button, box=(left + 28, bottom - 24 - button_height, right - 28, bottom - 24),
                     font_size=26)


def _draw_phone_body(width: int,
                     height: int) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Give me a phone's black body and the box of its white screen."""

    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(xy=(0, 0, width - 1, height - 1), radius=84, fill=FRAME_BLACK)
    screen_box = (22, 22, width - 23, height - 23)
    draw.rounded_rectangle(xy=screen_box, radius=64, fill=PAPER)
    draw.rounded_rectangle(xy=(width // 2 - 80, 40, width // 2 + 80, 72), radius=16, fill=FRAME_BLACK)

    return canvas, screen_box


def _draw_browser_body(width: int,
                       height: int,
                       address: str) -> tuple[Image.Image, int]:
    """Give me a browser window with its address bar, and the y where its page starts."""

    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(xy=(0, 0, width - 1, height - 1), radius=26, fill=PAGE_GREY, outline=LINE_GREY, width=3)
    draw.rounded_rectangle(xy=(0, 0, width - 1, 84), radius=26, fill=BUBBLE_GREY)
    draw.rectangle(xy=(0, 60, width - 1, 84), fill=BUBBLE_GREY)
    for order, colour in enumerate(WINDOW_DOT_COLOURS):
        x = 40 + order * 34
        draw.ellipse(xy=(x - 11, 31, x + 11, 53), fill=colour)
    draw.rounded_rectangle(xy=(170, 20, width - 40, 64), radius=22, fill=PAPER)
    address_font = _find_fitting_font(text=address, weight="Regular", size=26, width=width - 40 - 196 - 26)
    draw.text(xy=(196, 42), text=address, font=address_font, fill=MUTED_INK, anchor="lm")

    return canvas, 84


def _draw_shop(spec: dict,
               picture_paths: dict[str, str]) -> Image.Image:
    """A shop's page: its name across the top and a row (or, on a phone, a grid) of product tiles."""

    tiles = spec["tiles"]
    button = spec.get("button")
    tile_height = 470 + (64 if button else 0) + (40 if any(tile.get("price") for tile in tiles) else 0)
    if spec.get("device") == "phone":
        columns = 1 if len(tiles) == 1 else 2
        rows = (len(tiles) + columns - 1) // columns
        tile_height = int(tile_height * 0.8)
        canvas, (screen_left, screen_top, screen_right, _) = _draw_phone_body(width=760,
                                                                              height=320 + rows * (tile_height + 28))
        page_left, page_right, title_y = screen_left + 28, screen_right - 28, screen_top + 120
    else:
        columns = len(tiles)
        # a page with no address of its own shows its title as one ("Stride shoes" at stride-shoes.com)
        address = spec.get("address") or re.sub(r"[^a-z0-9]+", "-", spec["title"].lower()).strip("-") + ".com"
        canvas, page_top = _draw_browser_body(width=1500, height=84 + 150 + tile_height + 60, address=address)
        page_left, page_right, title_y = 48, 1500 - 48, page_top + 75
    draw = ImageDraw.Draw(canvas)
    title_font = _find_fitting_font(text=spec["title"], weight="Bold", size=48, width=page_right - page_left)
    draw.text(xy=(page_left, title_y), text=spec["title"], font=title_font, fill=INK, anchor="lm")
    tile_width = (page_right - page_left - (columns - 1) * 28) // columns
    for order, tile in enumerate(tiles):
        left = page_left + (order % columns) * (tile_width + 28)
        top = title_y + 60 + (order // columns) * (tile_height + 28)
        _draw_tile(canvas=canvas, tile=tile, picture_path=picture_paths[tile["picture"]],
                   box=(left, top, left + tile_width, top + tile_height), button=button)

    return canvas


def _draw_ad(spec: dict,
             picture_paths: dict[str, str]) -> Image.Image:
    """An advert: a warm card with a slanted band, the brand, a large headline, the product, a tilted offer sticker
    and a button."""

    size = 1080
    canvas = Image.new("RGBA", (size, size), AD_BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    draw.polygon(xy=[(0, 700), (size, 420), (size, size), (0, size)], fill=AD_BAND)
    if spec.get("brand"):
        brand_font = _find_fitting_font(text=spec["brand"].upper(), weight="Bold", size=34, width=size - 128)
        draw.text(xy=(64, 80), text=spec["brand"].upper(), font=brand_font, fill=INK, anchor="lm")
    # the headline is made smaller until it fits in three lines, none wider than the card
    headline_size = 84
    headline_font = _load_font(weight="Bold", size=headline_size)
    headline_lines = _wrap_text(text=spec["headline"], font=headline_font, width=size - 128)
    while headline_size > MIN_FONT_PX and (len(headline_lines) > 3 or max((headline_font.getlength(line)
                                                                           for line in headline_lines), default=0)
                                           > size - 128):
        headline_size -= 2
        headline_font = _load_font(weight="Bold", size=headline_size)
        headline_lines = _wrap_text(text=spec["headline"], font=headline_font, width=size - 128)
    line_height = round(headline_size * 96 / 84)
    for order, line in enumerate(headline_lines):
        draw.text(xy=(64, 150 + order * line_height), text=line, font=headline_font, fill=INK)
    # the product fills the room between the headline and the button: in a fixed box under a one-line headline it
    # stood small in an empty card
    headline_bottom = 150 + len(headline_lines) * line_height
    _draw_picture_contained(canvas=canvas, picture_path=picture_paths[spec["picture"]],
                     box=(140, headline_bottom + 40, size - 80, size - 170))
    if spec.get("offer"):
        offer_font = _find_fitting_font(text=spec["offer"], weight="Bold", size=40, width=size // 2)
        sticker_width = int(offer_font.getlength(spec["offer"])) + 80
        sticker = Image.new("RGBA", (sticker_width, 110), (0, 0, 0, 0))
        sticker_draw = ImageDraw.Draw(sticker)
        sticker_draw.rounded_rectangle(xy=(0, 0, sticker_width - 1, 109), radius=30, fill=OFFER_RED)
        _draw_centred_text(draw=sticker_draw, text=spec["offer"], font=offer_font, centre=(sticker_width / 2, 55),
                           fill=PAPER)
        sticker = sticker.rotate(angle=-8, expand=True, resample=Image.BICUBIC)
        canvas.alpha_composite(sticker, dest=(size - 40 - sticker.width, headline_bottom + 10))
    button_font = _find_fitting_font(text=spec["button"], weight="Bold", size=40, width=size - 128 - 110)
    button_width = int(button_font.getlength(spec["button"])) + 110
    draw.rounded_rectangle(xy=(64, size - 140, 64 + button_width, size - 50), radius=45, fill=INK)
    _draw_centred_text(draw=draw, text=spec["button"], font=button_font, centre=(64 + button_width / 2, size - 95),
                       fill=PAPER)
    # the card's corners rounded: everything outside them is see-through
    corner_mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(corner_mask).rounded_rectangle(xy=(0, 0, size - 1, size - 1), radius=48, fill=255)
    canvas.putalpha(corner_mask)

    return canvas


def _draw_chat(spec: dict,
               words_dict: dict[str, str]) -> Image.Image:
    """A chat on a phone: the other person's name at the top (`words_dict`'s word for a chat when none is given),
    their messages grey on the left, mine blue on the right."""

    font = _load_font(weight="Regular", size=34)
    bubble_width = 440
    wrapped_list = [_wrap_text(text=message["text"], font=font, width=bubble_width - 56)
                    for message in spec["messages"]]
    bubbles_height = sum(len(lines) * 46 + 44 + 24 for lines in wrapped_list)
    canvas, (screen_left, screen_top, screen_right, _) = _draw_phone_body(width=640,
                                                                          height=max(900, 340 + bubbles_height))
    draw = ImageDraw.Draw(canvas)
    title = spec.get("title") or words_dict["chat"]
    # the name's row sits under the phone's notch, which hid the middle of a long name
    header_y = screen_top + 88
    draw.rectangle(xy=(screen_left + 40, header_y + 42, screen_right - 40, header_y + 44), fill=LINE_GREY)
    draw.ellipse(xy=(screen_left + 40, header_y - 30, screen_left + 100, header_y + 30), fill=BUTTON_BLUE)
    _draw_centred_text(draw=draw, text=title[:1].upper(), font=_load_font(weight="Bold", size=30),
                       centre=(screen_left + 70, header_y), fill=PAPER)
    title_font = _find_fitting_font(text=title, weight="Bold", size=34, width=screen_right - 40 - (screen_left + 120))
    draw.text(xy=(screen_left + 120, header_y), text=title, font=title_font, fill=INK, anchor="lm")
    y = header_y + 82
    for message, lines in zip(spec["messages"], wrapped_list):
        is_mine = message["from"] == "me"
        width = int(max((font.getlength(line) for line in lines), default=0)) + 56
        height = len(lines) * 46 + 44
        left = screen_right - 32 - width if is_mine else screen_left + 32
        bubble_fill = BUTTON_BLUE if is_mine else BUBBLE_GREY
        text_fill = PAPER if is_mine else INK
        draw.rounded_rectangle(xy=(left, y, left + width, y + height), radius=30, fill=bubble_fill)
        for order, line in enumerate(lines):
            draw.text(xy=(left + 28, y + 22 + order * 46), text=line, font=font, fill=text_fill)
        y += height + 24

    return canvas


def _draw_receipt(spec: dict,
                  words_dict: dict[str, str]) -> Image.Image:
    """A receipt: the shop's name, one line per item with its amount, a dashed rule and the total in bold, under
    `words_dict`'s word for a total."""

    width = 720
    text_width = width - 96                                 # the room between the paper's two 48 px margins
    gap = 24                                                # kept between an item and its amount
    height = 230 + len(spec["lines"]) * 56 + 150 + (60 if spec.get("note") else 0)
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    tooth = 24
    outline = [(0, 0), (width, 0), (width, height - tooth)]
    outline += [(width - step * tooth - tooth / 2, height - (0 if step % 2 == 0 else tooth))
                for step in range(width // tooth)]
    outline += [(0, height - tooth)]
    draw.polygon(xy=outline, fill=RECEIPT_PAPER)
    title_font = _find_fitting_font(text=spec["title"].upper(), weight="Bold", size=42, width=text_width)
    _draw_centred_text(draw=draw, text=spec["title"].upper(), font=title_font, centre=(width / 2, 80), fill=INK)
    for x in range(40, width - 40, 22):
        draw.line(xy=[(x, 150), (x + 11, 150)], fill=MUTED_INK, width=3)
    y = 190
    for line in spec["lines"]:
        amount_font = _find_fitting_font(text=line["amount"], weight="Regular", size=34, width=text_width * 0.4)
        item_width = text_width - amount_font.getlength(line["amount"]) - gap
        item_font = _find_fitting_font(text=line["item"], weight="Regular", size=34, width=item_width)
        draw.text(xy=(48, y), text=line["item"], font=item_font, fill=INK, anchor="lm")
        draw.text(xy=(width - 48, y), text=line["amount"], font=amount_font, fill=INK, anchor="rm")
        y += 56
    for x in range(40, width - 40, 22):
        draw.line(xy=[(x, y), (x + 11, y)], fill=MUTED_INK, width=3)
    total_word_font = _find_fitting_font(text=words_dict["total"], weight="Bold", size=46, width=(text_width - gap) / 2)
    total_font = _find_fitting_font(text=spec["total"], weight="Bold", size=46, width=(text_width - gap) / 2)
    draw.text(xy=(48, y + 60), text=words_dict["total"], font=total_word_font, fill=INK, anchor="lm")
    draw.text(xy=(width - 48, y + 60), text=spec["total"], font=total_font, fill=INK, anchor="rm")
    if spec.get("note"):
        note_font = _find_fitting_font(text=spec["note"], weight="Regular", size=30, width=text_width)
        _draw_centred_text(draw=draw, text=spec["note"], font=note_font, centre=(width / 2, y + 140), fill=MUTED_INK)

    return canvas


def _draw_signup(spec: dict) -> Image.Image:
    """A sign-up or log-in form on a phone: its title, each field's label over a box holding an example value, and a
    wide button; every word is the worker's, in the video's language."""

    field_pitch = 150                                        # a label, its box and the gap to the next field
    canvas, (screen_left, screen_top, screen_right, _) = _draw_phone_body(
        width=640, height=max(900, 400 + len(spec["fields"]) * field_pitch + 150))
    draw = ImageDraw.Draw(canvas)
    page_left, page_right = screen_left + 44, screen_right - 44
    # the title sits under the phone's notch, as a chat's name does
    title_font = _find_fitting_font(text=spec["title"], weight="Bold", size=46, width=page_right - page_left)
    draw.text(xy=(page_left, screen_top + 130), text=spec["title"], font=title_font, fill=INK, anchor="lm")
    y = screen_top + 210
    for field in spec["fields"]:
        label_font = _find_fitting_font(text=field["label"], weight="SemiBold", size=28, width=page_right - page_left)
        draw.text(xy=(page_left, y), text=field["label"], font=label_font, fill=MUTED_INK, anchor="lm")
        box = (page_left, y + 26, page_right, y + 106)
        draw.rounded_rectangle(xy=box, radius=18, fill=PAPER, outline=LINE_GREY, width=3)
        value_font = _find_fitting_font(text=field["value"], weight="Regular", size=32, width=page_right - page_left - 56)
        draw.text(xy=(page_left + 28, (box[1] + box[3]) / 2), text=field["value"], font=value_font, fill=INK,
                  anchor="lm")
        y += field_pitch
    _draw_button(draw=draw, text=spec["button"], box=(page_left, y + 10, page_right, y + 100), font_size=34)

    return canvas


def _describe_schema_error(error: jsonschema.ValidationError) -> str:
    """Give me one broken rule of a screen's words in plain words, with the limit's number: round 9's finding said
    only "is too long", and the designer had to guess how long a title may be."""

    where = "/".join(str(part) for part in error.absolute_path) or "the words"
    limit = error.validator_value
    if error.validator == "maxLength":
        return f"{where} has {len(error.instance)} characters, at most {limit}"
    if error.validator == "minLength":
        return f"{where} is empty, at least {limit} character"
    if error.validator == "maxItems":
        return f"{where} has {len(error.instance)} items, at most {limit}"
    if error.validator == "minItems":
        return f"{where} has {len(error.instance)} items, at least {limit}"

    return f"{where}: {error.message}"


def _list_limits(schema: dict,
                 where: str) -> list[str]:
    """Give me every length and count limit under `schema`, each as "<field> at most N characters"."""

    limit_list: list[str] = []
    for name, field_schema in schema.get("properties", {}).items():
        field_where = f"{where}{name}"
        if "maxLength" in field_schema:
            limit_list.append(f"{field_where} at most {field_schema['maxLength']} characters")
        if field_schema.get("type") == "array":
            limit_list.append(f"{field_where} {field_schema['minItems']} to {field_schema['maxItems']} items")
            limit_list += _list_limits(schema=field_schema["items"], where=f"{field_where}[].")

    return limit_list


def describe_screen_limits(kind: str) -> str:
    """Give me the length and count limits of one screen kind's words, as a finding's fix and the instructions say
    them: "title at most 28 characters, lines 1 to 8 items, ..."."""

    return ", ".join(_list_limits(schema=SCREEN_SCHEMAS[kind], where=""))


def is_form_screen_words(words: str) -> bool:
    """Say whether photo words ask for a sign-up or log-in screen, which `screen:signup` draws: round 11's searches
    for one found an old phone showing a menu and a puzzle game's page."""

    lowered = words.lower()

    return bool(FORM_WORDS.search(lowered)) and bool(SCREEN_THING_WORDS.search(lowered))


def is_kind_spec(words: str) -> bool:
    """Say whether a screen look names its kind and its words (`ad {...}`), rather than plain words for a shop."""

    return bool(re.match(rf"^({'|'.join(SCREEN_KINDS)})\s*\{{", words.strip()))


def read_screen_spec(words: str,
                     report: ValidationReport) -> dict | None:
    """Give me the kind and words of a `screen:<kind> {...}` look as one dict with its `kind`; None, with the finding
    in `report`, when its words do not fit the kind."""

    kind, _, json_text = words.strip().partition(" ")
    try:
        fields = json.loads(json_text)
    except json.JSONDecodeError as failed:
        report.add("SCREEN_SPEC", f"`screen:{kind}` is not followed by one JSON object: {failed}",
                   fix=f"write the kind, a space and its words as JSON, as in: {SCREEN_SYNTAX}")
        return None
    validator = jsonschema.Draft202012Validator(SCREEN_SCHEMAS[kind])
    error_list = sorted(validator.iter_errors(fields), key=lambda error: error.json_path)
    if error_list:
        broken_list = [_describe_schema_error(error) for error in error_list]
        report.add("SCREEN_SPEC", f"`screen:{kind}`: {'; '.join(broken_list)}",
                   fix=f"keep the {kind}'s words within its limits ({describe_screen_limits(kind)}), in its shape, "
                       f"as in: {SCREEN_SYNTAX}")
        return None

    return {"kind": kind, **fields}


def find_plain_shop_words(words: str) -> list[str]:
    """Give me the words of a plain-words screen that say what the shop sells ("online shoe shop" gives "shoe")."""

    return [word for word in re.findall(r"[a-z0-9]+", words.lower()) if word not in SHOP_WORDS]


def build_plain_shop_spec(words: str,
                          tile_name_list: list[str],
                          language: str) -> dict:
    """Give me a shop page named by the plain words, one tile per library object found, each with an "Add to cart"
    button in the video's `language`; no price is invented."""

    tiles = [{"picture": f"object:{name}", "label": name.capitalize()[:20]}
             for name in tile_name_list[:MAX_PLAIN_TILES]]
    button = SCREEN_WORDS_DICT[language]["add_to_cart"]

    return {"kind": "shop", "title": " ".join(words.split()).capitalize()[:30], "tiles": tiles, "button": button}


def list_picture_names(spec: dict) -> list[str]:
    """Give me every picture name a screen shows, in order: the ad's product, the shop's tiles."""

    if spec["kind"] == "ad":
        return [spec["picture"]]
    if spec["kind"] == "shop":
        return [tile["picture"] for tile in spec["tiles"]]

    return []


def draw_screen(spec: dict,
                picture_paths: dict[str, str],
                language: str) -> Path:
    """Give me the PNG of the screen `spec` describes, drawn once and kept; `picture_paths` maps each of its picture
    names to the file it stands for, and the words no worker writes ("TOTAL") are in the video's `language`."""

    words_dict = SCREEN_WORDS_DICT[language]
    key_text = json.dumps({"version": DRAW_VERSION, "spec": spec, "pictures": picture_paths, "language": language},
                          sort_keys=True)
    target = SCREEN_DIR / f"{hashlib.sha256(key_text.encode('utf-8')).hexdigest()[:24]}.png"
    if target.is_file():
        return target
    if spec["kind"] == "ad":
        canvas = _draw_ad(spec=spec, picture_paths=picture_paths)
    elif spec["kind"] == "shop":
        canvas = _draw_shop(spec=spec, picture_paths=picture_paths)
    elif spec["kind"] == "chat":
        canvas = _draw_chat(spec=spec, words_dict=words_dict)
    elif spec["kind"] == "signup":
        canvas = _draw_signup(spec=spec)
    else:
        canvas = _draw_receipt(spec=spec, words_dict=words_dict)
    SCREEN_DIR.mkdir(parents=True, exist_ok=True)
    canvas.save(target)

    return target
