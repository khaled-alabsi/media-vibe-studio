"""The photographed surfaces and the room of the poker table look (`renderer_web/kit/poker_*.mjs`), 34 MB: where each file goes below
`assets/downloaded/poker/`, where it comes from and its SHA-256. All are from Poly Haven (CC0). The hand is the highway look's."""

from __future__ import annotations

from services.highway_asset_files import HAVEN

# the file below the folder, its address below HAVEN, its SHA-256
HAVEN_FILES = (
    ("surfaces/caban_Diffuse.jpg", "Textures/jpg/2k/caban/caban_diff_2k.jpg",
     "c616fd58f9e0b484e664094d47632bd9d0d2247d943389b69e0e89465a68af77"),
    ("surfaces/caban_nor_gl.jpg", "Textures/jpg/2k/caban/caban_nor_gl_2k.jpg",
     "837c536aebd668d449bd4c7b119d38767e9c4b58f3cdc8bfd25f233dcb628ea6"),
    ("surfaces/caban_Rough.jpg", "Textures/jpg/2k/caban/caban_rough_2k.jpg",
     "348e880c441d8fe5002836962159aa5364e4eaa61b945dc90cc1efc34fd878fe"),
    ("surfaces/dark_wood_Diffuse.jpg", "Textures/jpg/2k/dark_wood/dark_wood_diff_2k.jpg",
     "ff811f97ab46f1148f2753451fd9d64abf0ab9101e85922ed9f45fc3595a3cf2"),
    ("surfaces/dark_wood_nor_gl.jpg", "Textures/jpg/2k/dark_wood/dark_wood_nor_gl_2k.jpg",
     "624c7262c726cbc7da8ad02941dc6c95dec104fdc20e2804560ea112814b1d5d"),
    ("surfaces/dark_wood_Rough.jpg", "Textures/jpg/2k/dark_wood/dark_wood_rough_2k.jpg",
     "09eb42a24aeadcd5dd04d19f89d8df4116fd9cdbd405d0dab17e263b54ece133"),
    ("surfaces/brown_leather_Diffuse.jpg", "Textures/jpg/2k/brown_leather/brown_leather_albedo_2k.jpg",
     "b0de2403a31efa31e501b0028c0bd8e504d5bd6318f4a5ce90c550c3067f96d8"),
    ("surfaces/brown_leather_nor_gl.jpg", "Textures/jpg/2k/brown_leather/brown_leather_nor_gl_2k.jpg",
     "3386277290af50b4d464dc9a9f195bbf8dd6f137b9ae0274552397d2f0135c98"),
    ("surfaces/brown_leather_Rough.jpg", "Textures/jpg/2k/brown_leather/brown_leather_rough_2k.jpg",
     "8a47afca2630310849034fe40ca9497db0956c67c0d933e6efd49d3cd2befe83"),
    ("surfaces/rough_linen_Diffuse.jpg", "Textures/jpg/1k/rough_linen/rough_linen_diff_1k.jpg",
     "04897d7611d7390ddf5b2c6f7273f448dfc48341fdbd1f4f207fa30b331d7f57"),
    ("surfaces/rough_linen_nor_gl.jpg", "Textures/jpg/1k/rough_linen/rough_linen_nor_gl_1k.jpg",
     "e2402166d1a489f7414814e69e1836ab672aa24e30bec2d41fea356f81687e53"),
    ("surfaces/rough_linen_Rough.jpg", "Textures/jpg/1k/rough_linen/rough_linen_rough_1k.jpg",
     "734ad6718841a6e296aacaa6e9ee2e1686eed5f62bb8d71c915c5605e162bcb4"),
    ("rooms/cowboy_town_saloon.hdr", "HDRIs/hdr/2k/cowboy_town_saloon_2k.hdr",
     "c4075b18ad3cd9cf7d1e64e33972d88340cee602a16c7e266eb9c1a37632a05b"),
)

# every file as (target below assets/downloaded/, address, SHA-256)
POKER_FILES = tuple((f"poker/{target}", f"{HAVEN}/{tail}", sha256) for target, tail, sha256 in HAVEN_FILES)
