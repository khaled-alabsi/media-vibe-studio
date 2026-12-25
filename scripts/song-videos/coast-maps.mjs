// Draws flat maps of coasts round the point 0 of w -> lead * w + w * w, one tile for each lead, on one picture.
// node coast-maps.mjs <out.png> "<arms>,<over>,<grow>,<skew>;..."     lead = grow * e^(i (2 pi over / arms + skew))
import {writeFileSync} from "node:fs";
import {deflateSync} from "node:zlib";

const [out, text] = process.argv.slice(2);
const list = text.split(";").map((item) => item.split(",").map(Number));
const CELL = 250, COLS = 7, SMALL = 0.0005, REACH = 2.6;
const rows = Math.ceil(list.length / COLS), wide = CELL * COLS, high = CELL * rows;
const picture = Buffer.alloc((wide * 3 + 1) * high);

list.forEach(([arms, over, grow, skew], tile) => {
  const angle = (2 * Math.PI * over) / arms + skew, a = grow * Math.cos(angle), b = grow * Math.sin(angle);
  for (let j = 0; j < CELL; j += 1) for (let i = 0; i < CELL; i += 1) {
    const px = ((i + 0.5) / CELL - 0.5) * 2 * REACH, py = ((j + 0.5) / CELL - 0.5) * 2 * REACH, away = Math.hypot(px, py);
    let x = px * SMALL, y = py * SMALL, slope = SMALL, count = 0, two = 0;
    for (; count < 220; count += 1) {
      two = x * x + y * y;
      if (two > 1e8) break;
      slope *= Math.hypot(a + 2 * x, b + 2 * y);
      [x, y] = [a * x - b * y + x * x - y * y, a * y + b * x + 2 * x * y];
    }
    const far = Math.sqrt(two), d = two > 1e8 ? (0.5 * far * Math.log(far)) / slope : 0, u = d / away;
    const level = count - Math.log2(Math.log(Math.max(far, 1.01)) / 9.21), line = Math.abs((level % 1) - 0.5) < 0.08 ? 60 : 0;
    const at = (Math.floor(tile / COLS) * CELL + j) * (wide * 3 + 1) + 1 + ((tile % COLS) * CELL + i) * 3;
    const land = Math.max(0, 1 - u / 0.15), edge = i === 0 || j === 0;
    const colour = edge ? [255, 255, 0] : d === 0 ? [150, 40, 40] : [land * 230 + line, land * 190 + line, 30 + u * 260 + line];
    colour.forEach((value, k) => { picture[at + k] = Math.min(255, value); });
  }
});

const chunk = (name, data) => {
  const body = Buffer.concat([Buffer.from(name), data]);
  let crc = ~0;
  for (const byte of body) { crc ^= byte; for (let k = 0; k < 8; k += 1) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0); }
  const [length, end] = [Buffer.alloc(4), Buffer.alloc(4)];
  length.writeUInt32BE(data.length);
  end.writeUInt32BE(~crc >>> 0);
  return Buffer.concat([length, body, end]);
};
const head = Buffer.alloc(13);
head.writeUInt32BE(wide, 0);
head.writeUInt32BE(high, 4);
head.set([8, 2, 0, 0, 0], 8);
writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", head), chunk("IDAT", deflateSync(picture)), chunk("IEND", Buffer.alloc(0))]));
