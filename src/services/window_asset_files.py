"""The photographed surfaces, the sky and the things of the lit windows look (`renderer_web/kit/windows_*.mjs`), 57 MB: where each file goes
below `assets/downloaded/windows/`, where it comes from and its SHA-256. All are from Poly Haven (CC0). The blinds' linen is the poker
table look's."""

from __future__ import annotations

from services.highway_asset_files import HAVEN

# the file below the folder, its address below HAVEN, its SHA-256
HAVEN_FILES = (
    ("surfaces/red_brick_Diffuse.jpg", "Textures/jpg/2k/red_brick/red_brick_diff_2k.jpg",
     "a1ae5ba7e63026971ceaf68ebbcf8982d9c2dadde1c99996c49b8ac1160af995"),
    ("surfaces/red_brick_nor_gl.jpg", "Textures/jpg/2k/red_brick/red_brick_nor_gl_2k.jpg",
     "dd2ce5b5c42f04f02fce555d53eae42503733a0a42e76ae9a18bfb9d0680da5b"),
    ("surfaces/red_brick_Rough.jpg", "Textures/jpg/2k/red_brick/red_brick_rough_2k.jpg",
     "b8b6b882b467647162433914b3e4db16e91852a0bdf866e6bcea4a76683ea00d"),
    ("surfaces/concrete_wall_006_Diffuse.jpg", "Textures/jpg/2k/concrete_wall_006/concrete_wall_006_diff_2k.jpg",
     "daee26f5b5dae37e3fb2947c64f4045fd4e6d3b89884eb0d878ba6414746e8e8"),
    ("surfaces/concrete_wall_006_nor_gl.jpg", "Textures/jpg/2k/concrete_wall_006/concrete_wall_006_nor_gl_2k.jpg",
     "22bd9c17a6dfe3441f671cba1b40e2329767c79b6472004d1633aeac368d5210"),
    ("surfaces/concrete_wall_006_Rough.jpg", "Textures/jpg/2k/concrete_wall_006/concrete_wall_006_rough_2k.jpg",
     "4c463e871c50def9252c38a81e06624ff2fcd8c9ffcdd54534524efacba286ed"),
    ("surfaces/concrete_pavement_Diffuse.jpg", "Textures/jpg/2k/concrete_pavement/concrete_pavement_diff_2k.jpg",
     "e5a1cecfe7765cc0b24a6ab0abf492bd21c9e7af64e97fc46ef6021d0645fbd3"),
    ("surfaces/concrete_pavement_nor_gl.jpg", "Textures/jpg/2k/concrete_pavement/concrete_pavement_nor_gl_2k.jpg",
     "72def937e418ccc9d7736c9b1f51ae22a127fa2a53a54f4d1fe4d3cf828b781c"),
    ("surfaces/concrete_pavement_Rough.jpg", "Textures/jpg/2k/concrete_pavement/concrete_pavement_rough_2k.jpg",
     "e97b7d190dcda5a842813502505bf3d1b2348b4cad57b1d51d1bcc694a92d137"),
    ("surfaces/wood_table_worn_Diffuse.jpg", "Textures/jpg/1k/wood_table_worn/wood_table_worn_diff_1k.jpg",
     "092ab3465a6a24b24d092ea86865f332c3bd239b8eb2fd664b70357082031a3f"),
    ("surfaces/wood_table_worn_nor_gl.jpg", "Textures/jpg/1k/wood_table_worn/wood_table_worn_nor_gl_1k.jpg",
     "0d494f3fe08320a05f0f966a7a3ca3c4cd6e3f7cde5b176b9bc167b5593fd00d"),
    ("surfaces/wood_table_worn_Rough.jpg", "Textures/jpg/1k/wood_table_worn/wood_table_worn_rough_1k.jpg",
     "ebc4a15d7d3495ee1b67ba18f67bffcefac3f93881d1394fa3e22a25f9fe5c72"),
    ("skies/qwantani_dusk_2_puresky.hdr", "HDRIs/hdr/2k/qwantani_dusk_2_puresky_2k.hdr",
     "440d1b5d29c79bea0985a13777642df6829e80399602a9d5f39bc20203ae6d1b"),
    ("models/vintage_suitcase/vintage_suitcase.gltf", "Models/gltf/2k/vintage_suitcase/vintage_suitcase_2k.gltf",
     "fded41843f1d426aebadfea80d2a0b9268049b996ce7364278ddf9b6e18ad745"),
    ("models/vintage_suitcase/vintage_suitcase.bin", "Models/gltf/8k/vintage_suitcase/vintage_suitcase.bin",
     "8a29ec4465a213c8d81b2d472358eae295da3221b54bebeae699f0d2cb7a32eb"),
    ("models/vintage_suitcase/textures/vintage_suitcase_01_arm_2k.jpg", "Models/jpg/2k/vintage_suitcase/vintage_suitcase_01_arm_2k.jpg",
     "5a696cdd9ac9e583a7d775d7b317994bd39aab4f4f07e61d7ec68f5c154b0672"),
    ("models/vintage_suitcase/textures/vintage_suitcase_01_diff_2k.jpg", "Models/jpg/2k/vintage_suitcase/vintage_suitcase_01_diff_2k.jpg",
     "f3d17fb4023cb59f0cdbc74027163d2336455d268b4517a48b1ead084b32aca4"),
    ("models/vintage_suitcase/textures/vintage_suitcase_01_nor_gl_2k.jpg", "Models/jpg/2k/vintage_suitcase/vintage_suitcase_01_nor_gl_2k.jpg",
     "ce79ebf2f20eefbf3c265af3c7fb08d4375fdecd1402d3b4dcec0b509fc25ef8"),
    ("models/vintage_suitcase/textures/vintage_suitcase_02_arm_2k.jpg", "Models/jpg/2k/vintage_suitcase/vintage_suitcase_02_arm_2k.jpg",
     "0c53ba2096048d93640a944882b156e204335523595c15cf00fe3ec73037ce29"),
    ("models/vintage_suitcase/textures/vintage_suitcase_02_diff_2k.jpg", "Models/jpg/2k/vintage_suitcase/vintage_suitcase_02_diff_2k.jpg",
     "c04e1e4f801e2a602658a7039f50c9426c42efb019237e34f841faaaf44f5fb9"),
    ("models/vintage_suitcase/textures/vintage_suitcase_02_nor_gl_2k.jpg", "Models/jpg/2k/vintage_suitcase/vintage_suitcase_02_nor_gl_2k.jpg",
     "eed991c879b18e5f8bb67ceb4f3c54d86ca852814e235b041b8d324401403507"),
    ("models/street_lamp_01/street_lamp_01.gltf", "Models/gltf/2k/street_lamp_01/street_lamp_01_2k.gltf",
     "d4f1c69cc433a5ee4b51035d6df3a0f1aaa2584ca6305bd2c02c93505e707f3e"),
    ("models/street_lamp_01/street_lamp_01.bin", "Models/gltf/8k/street_lamp_01/street_lamp_01.bin",
     "c283db9b6d95835d9e8fc1692829acadcb21a0623b2daaa7231cec1440488401"),
    ("models/street_lamp_01/textures/street_lamp_01_arm_2k.jpg", "Models/jpg/2k/street_lamp_01/street_lamp_01_arm_2k.jpg",
     "dadbbf2c75473587e6023d3555f81ea4fcb899976405c61aada539c6078e24e2"),
    ("models/street_lamp_01/textures/street_lamp_01_diff_2k.jpg", "Models/jpg/2k/street_lamp_01/street_lamp_01_diff_2k.jpg",
     "c50a25bb68902c9e5909160924f615b4c58f31600e175c6aa976cc7b623ce41c"),
    ("models/street_lamp_01/textures/street_lamp_01_nor_gl_2k.jpg", "Models/jpg/2k/street_lamp_01/street_lamp_01_nor_gl_2k.jpg",
     "b63b40563939f3f1b2bb2bd45525f184c9d71d124020414d2f6dd0e8671e7611"),
)

# every file as (target below assets/downloaded/, address, SHA-256)
WINDOW_FILES = tuple((f"windows/{target}", f"{HAVEN}/{tail}", sha256) for target, tail, sha256 in HAVEN_FILES)
