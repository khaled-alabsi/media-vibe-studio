// How headless Chromium is started for a template's page: the renderer and the tests' probe draw it the same way.

import {readFile} from "node:fs/promises";
import path from "node:path";

// A tool whose contract says `graphics.needs_graphics_card` is drawn on this machine's graphics card: headless Chromium draws 3D in software
// otherwise, many times slower. A machine without one still draws it, slowly.
const GRAPHICS_CARD_FLAGS = {win32: ["--use-angle=d3d11"], darwin: ["--use-angle=metal"], linux: ["--use-angle=vulkan", "--enable-features=Vulkan"]};

async function needsGraphicsCard(templatesDir, template) {
  const contract = JSON.parse(await readFile(path.join(templatesDir, `${template}.contract.json`), "utf8"));

  return Boolean(contract.graphics?.needs_graphics_card);
}

// Give me the flags of a browser that draws these templates, whose contracts stand in `templatesDir`.
export async function listBrowserFlags(templatesDir, templateList) {
  const isCardNeeded = (await Promise.all(templateList.map((template) => needsGraphicsCard(templatesDir, template)))).includes(true);
  const cardFlags = isCardNeeded
    ? [...(GRAPHICS_CARD_FLAGS[process.platform] || []), "--enable-gpu", "--ignore-gpu-blocklist", "--force_high_performance_gpu", "--enable-unsafe-swiftshader"] : [];

  return ["--allow-file-access-from-files", ...cardFlags];
}
