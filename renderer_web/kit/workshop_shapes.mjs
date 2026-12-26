// The shapes a motorcycle is made of: smooth lofted bodies, tubes, rods and plates. Forward is +z, up is +y.
import * as THREE from "three";

export const vec = (x, y, z) => new THREE.Vector3(x, y, z);

// A closed body whose cross sections change along +z. A section is [z, centreY, halfWide, halfHigh, sharpTop, sharpBottom]: sharpness 2 is an ellipse, more
// is boxier. `dent` may push single points in or out (a knee hollow).
export function buildLoft(sectionList, {round = 36, fine = 4, dent = null} = {}) {
  const rowList = [], spotList = [], uvList = [], indexList = [], wide = round + 1;
  for (let place = 0; place < sectionList.length - 1; place += 1) {
    const four = [-1, 0, 1, 2].map((step) => sectionList[Math.min(sectionList.length - 1, Math.max(0, place + step))]);
    for (let part = 0; part < fine; part += 1) {
      const u = part / fine;
      rowList.push(four[1].map((_, index) => {
        const [a, b, c, d] = four.map((section) => section[index] ?? 2);
        return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3);
      }));
    }
  }
  rowList.push(sectionList.at(-1).slice());
  rowList.forEach(([z, y, half, high, top = 2, bottom = 2], row) => {
    for (let step = 0; step <= round; step += 1) {
      const turn = (step % round) / round * Math.PI * 2 - Math.PI / 2, cos = Math.cos(turn), sin = Math.sin(turn), power = 2 / Math.max(0.6, sin > 0 ? top : bottom);
      const push = dent ? 1 + dent(row / (rowList.length - 1), turn, z) : 1;
      spotList.push(Math.sign(cos) * Math.abs(cos) ** power * Math.max(half, 0.001) * push, y + Math.sign(sin) * Math.abs(sin) ** power * Math.max(high, 0.001) * push, z);
      uvList.push(step / round, row / (rowList.length - 1));
    }
  });
  for (let row = 0; row < rowList.length - 1; row += 1) {
    for (let step = 0; step < round; step += 1) {
      const at = row * wide + step;
      indexList.push(at, at + 1, at + wide, at + 1, at + wide + 1, at + wide);
    }
  }
  for (const [row, isEnd] of [[0, false], [rowList.length - 1, true]]) {
    const middle = spotList.length / 3;
    spotList.push(0, rowList[row][1], rowList[row][0]);
    uvList.push(0.5, isEnd ? 1 : 0);
    for (let step = 0; step < round; step += 1) {
      const at = row * wide + step;
      indexList.push(middle, isEnd ? at : at + 1, isEnd ? at + 1 : at);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(spotList, 3));
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uvList, 2));
  geometry.setIndex(indexList);
  geometry.computeVertexNormals();
  const sideList = geometry.attributes.normal, one = vec(0, 0, 0), two = vec(0, 0, 0);
  for (let row = 0; row < rowList.length; row += 1) {                                    // the first and the last point of a ring are one place
    one.fromBufferAttribute(sideList, row * wide);
    one.add(two.fromBufferAttribute(sideList, row * wide + wide - 1)).normalize();
    sideList.setXYZ(row * wide, one.x, one.y, one.z);
    sideList.setXYZ(row * wide + wide - 1, one.x, one.y, one.z);
  }

  return geometry;
}

export const buildTube = (pointList, radius, material, {steps = 40, round = 14, taper = null} = {}) => {
  const curve = new THREE.CatmullRomCurve3(pointList.map(([x, y, z]) => vec(x, y, z)), false, "centripetal"), geometry = new THREE.TubeGeometry(curve, steps, radius, round, false);
  if (taper) {
    const spots = geometry.attributes.position, spot = vec(0, 0, 0);
    for (let row = 0; row <= steps; row += 1) {
      const middle = curve.getPointAt(row / steps);
      for (let step = 0; step <= round; step += 1) {
        const at = row * (round + 1) + step;
        spot.fromBufferAttribute(spots, at).sub(middle).multiplyScalar(taper(row / steps)).add(middle);
        spots.setXYZ(at, spot.x, spot.y, spot.z);
      }
    }
    geometry.computeVertexNormals();
  }

  return new THREE.Mesh(geometry, material);
};

// A round bar from one point to another.
export function buildRod(from, to, radius, material, {round = 18, endRadius = radius} = {}) {
  const one = vec(...from), two = vec(...to), mesh = new THREE.Mesh(new THREE.CylinderGeometry(endRadius, radius, one.distanceTo(two), round), material);
  mesh.position.lerpVectors(one, two, 0.5);
  mesh.quaternion.setFromUnitVectors(vec(0, 1, 0), two.sub(one).normalize());

  return mesh;
}

// A plate cut to an outline seen from the side ([z, y] points), `thick` from left to right, with bevelled edges.
export function buildPlate(pointList, thick, material, {x = 0, bevel = 0.008} = {}) {
  const geometry = new THREE.ExtrudeGeometry(new THREE.Shape(pointList.map(([z, y]) => new THREE.Vector2(z, y))),
    {depth: thick, bevelEnabled: true, bevelSize: bevel, bevelThickness: bevel, bevelOffset: -bevel, bevelSegments: 3});
  geometry.rotateY(-Math.PI / 2).translate(x + thick / 2, 0, 0);

  return new THREE.Mesh(geometry, material);
}
