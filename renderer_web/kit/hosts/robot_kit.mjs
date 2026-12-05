// The robot kit: builds a robot's head from its description (head size, metal colours, screen, antenna) and poses its
// face from the same face numbers the face kit uses, so a robot host takes every feeling, blink, look and talking
// mouth a person host takes. The head is a rounded metal box with a glowing screen for a face: two eyes, two brows, a
// mouth that turns into a row of sound bars while it talks, and pink blush when it is happy. An antenna on top
// wobbles and its ball pulses with the time. Everything is built in code; nothing reads a random source.
//
// It works in the face kit's "head units": the head is about 2 units tall, centred on the origin, +y up, +z the way the
// face looks, +x the robot's own left. The caller scales the head group to metres.

import * as THREE from "three";
import {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";

const SCREEN_PIXELS = [512, 384];          // the screen's canvas, as wide as the screen face is in head units
const SCREEN_INSET = 0.22;                  // the screen sits this far in from the head's front edges, in head units
const SCREEN_LIFT = 0.012;                  // and floats this far in front of the metal
const EYE_SPREAD = 0.2;                     // each eye's centre this share of the screen's width from the middle
const EYE_HEIGHT_SHARE = 0.44;              // the eyes' centre, a share of the screen's height from the top
const EYE_WIDTH_PX = 74;
const EYE_HEIGHT_PX = 118;
const GAZE_SHIFT_PX = 44;                   // the eyes slide this far on the screen for a full look aside
const BROW_GAP_PX = 92;                     // a brow sits this far above its eye's centre
const BROW_PX_PER_UNIT = 520;               // a brow value of 0.1 head units lifts it 52 pixels
const MOUTH_HEIGHT_SHARE = 0.8;
const MOUTH_WIDTH_PX = 150;
const CORNER_PX_PER_UNIT = 520;
const OPEN_PX_PER_UNIT = 600;
const SOUND_BAR_COUNT = 7;

function drawRoundedRectangle(context, centreX, centreY, width, height, radius) {
  const left = centreX - width / 2;
  const top = centreY - height / 2;
  const corner = Math.min(radius, width / 2, height / 2);
  context.beginPath();
  context.moveTo(left + corner, top);                // roundRect does not exist before iOS 16: the same shape from four arcs
  context.arcTo(left + width, top, left + width, top + height, corner);
  context.arcTo(left + width, top + height, left, top + height, corner);
  context.arcTo(left, top + height, left, top, corner);
  context.arcTo(left, top, left + width, top, corner);
  context.closePath();
}

function buildRoundedPlaneGeometry(width, height, radius) {
  const shape = new THREE.Shape();
  const halfWidth = width / 2;
  const halfHeight = height / 2;
  shape.moveTo(-halfWidth + radius, -halfHeight);
  shape.lineTo(halfWidth - radius, -halfHeight);
  shape.quadraticCurveTo(halfWidth, -halfHeight, halfWidth, -halfHeight + radius);
  shape.lineTo(halfWidth, halfHeight - radius);
  shape.quadraticCurveTo(halfWidth, halfHeight, halfWidth - radius, halfHeight);
  shape.lineTo(-halfWidth + radius, halfHeight);
  shape.quadraticCurveTo(-halfWidth, halfHeight, -halfWidth, halfHeight - radius);
  shape.lineTo(-halfWidth, -halfHeight + radius);
  shape.quadraticCurveTo(-halfWidth, -halfHeight, -halfWidth + radius, -halfHeight);
  const geometry = new THREE.ShapeGeometry(shape, 12);
  // the shape's own uv runs in its units: map it onto the canvas, 0 to 1 across the screen
  const position = geometry.getAttribute("position");
  const uvList = [];
  for (let vertex = 0; vertex < position.count; vertex += 1) {
    uvList.push(position.getX(vertex) / width + 0.5, position.getY(vertex) / height + 0.5);
  }
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uvList, 2));
  return geometry;
}

// ---------------------------------------------------------------------------------------------------------------
// 1. The screen face, drawn from the face numbers

function drawEye(context, look, face, side, eyeX, eyeY, blink) {
  // side +1 is the robot's own left eye, which the viewer sees on the right
  const lidOpen = side > 0 ? face.lidOpenL : face.lidOpenR;
  const isHappy = face.cheek > 0.5;
  const isWide = lidOpen > 1.2;
  context.strokeStyle = look.screen.colour;
  context.fillStyle = look.screen.colour;
  context.lineCap = "round";
  if (isHappy && blink < 0.5) {
    // a happy robot's eyes are two arches, like ^ ^
    context.lineWidth = 22;
    context.beginPath();
    context.arc(eyeX, eyeY + 18, EYE_WIDTH_PX * 0.55, Math.PI * 1.1, Math.PI * 1.9);
    context.stroke();
    return;
  }
  const height = Math.max(10, EYE_HEIGHT_PX * Math.min(lidOpen, 1.25) * (1 - blink) * (1 - 0.35 * face.lidLower));
  const width = isWide ? EYE_WIDTH_PX * 1.3 : EYE_WIDTH_PX;
  if (isWide) {
    // a surprised robot's eyes are big rings with a dot inside
    context.lineWidth = 14;
    context.beginPath();
    context.ellipse(eyeX, eyeY, width * 0.62, Math.max(8, height * 0.55), 0, 0, Math.PI * 2);
    context.stroke();
    context.beginPath();
    context.arc(eyeX, eyeY, 14, 0, Math.PI * 2);
    context.fill();
    return;
  }
  drawRoundedRectangle(context, eyeX, eyeY, width, height, 30);
  context.fill();
  // a lid tilt cuts the eye's top on a slant: inward-down reads angry, outward-down reads sad
  const tilt = side * face.lidTilt;
  if (Math.abs(tilt) > 0.05) {
    context.save();
    context.globalCompositeOperation = "destination-out";
    const drop = Math.min(0.6, Math.abs(face.lidTilt)) * height;
    const innerX = eyeX - side * width * 0.75;
    const outerX = eyeX + side * width * 0.75;
    const top = eyeY - height / 2 - 4;
    context.beginPath();
    if (face.lidTilt > 0) {
      context.moveTo(innerX, top);
      context.lineTo(innerX, top + drop * 1.2);
      context.lineTo(outerX, top);
    } else {
      context.moveTo(outerX, top);
      context.lineTo(outerX, top + drop * 1.2);
      context.lineTo(innerX, top);
    }
    context.closePath();
    context.fill();
    context.restore();
  }
}

function drawBrow(context, look, face, side, eyeX, eyeY) {
  const inner = side > 0 ? face.browInnerL : face.browInnerR;
  const outer = side > 0 ? face.browOuterL : face.browOuterR;
  const halfWidth = EYE_WIDTH_PX * 0.62;
  const innerX = eyeX - side * halfWidth + side * face.browSqueeze * BROW_PX_PER_UNIT;
  const outerX = eyeX + side * halfWidth;
  const baseY = eyeY - BROW_GAP_PX;
  context.strokeStyle = look.screen.colour;
  context.lineWidth = 12;
  context.lineCap = "round";
  context.beginPath();
  context.moveTo(innerX, baseY - inner * BROW_PX_PER_UNIT);
  context.quadraticCurveTo(eyeX, baseY - (inner + outer) / 2 * BROW_PX_PER_UNIT - face.browArch * BROW_PX_PER_UNIT,
                           outerX, baseY - outer * BROW_PX_PER_UNIT);
  context.stroke();
}

function drawMouth(context, look, face, centreX, centreY, barPhase) {
  const width = MOUTH_WIDTH_PX * face.mouthWidth * (1 - 0.45 * face.mouthRound);
  const left = centreX - width / 2 + face.mouthShift * 400;
  const right = left + width;
  const leftY = centreY - face.cornerR * CORNER_PX_PER_UNIT;     // the viewer's left is the robot's right corner
  const rightY = centreY - face.cornerL * CORNER_PX_PER_UNIT;
  const open = face.mouthOpen * OPEN_PX_PER_UNIT;
  context.strokeStyle = look.screen.colour;
  context.fillStyle = look.screen.colour;
  context.lineCap = "round";
  if (open < 8) {
    // a closed mouth is one glowing line, smiling or frowning with its corners
    const middleY = centreY + (face.cornerL + face.cornerR) * CORNER_PX_PER_UNIT * 0.9 - face.lipPress * 4;
    context.lineWidth = 12;
    context.beginPath();
    context.moveTo(left, leftY);
    context.quadraticCurveTo((left + right) / 2, middleY, right, rightY);
    context.stroke();
    return;
  }
  if (face.mouthRound > 0.6) {
    // an "oh": a glowing ring
    context.lineWidth = 12;
    context.beginPath();
    context.ellipse((left + right) / 2, centreY + open * 0.2, Math.max(16, width * 0.4), open * 0.6 + 10, 0, 0,
                    Math.PI * 2);
    context.stroke();
    return;
  }
  // an open mouth is a row of sound bars, tallest in the middle, dancing with the phase the time gives
  const step = width / SOUND_BAR_COUNT;
  for (let bar = 0; bar < SOUND_BAR_COUNT; bar += 1) {
    const share = (bar + 0.5) / SOUND_BAR_COUNT;
    const middleWeight = Math.sin(share * Math.PI);
    const wobble = 0.55 + 0.45 * Math.abs(Math.sin(barPhase * 2.3 + bar * 1.7));
    const height = Math.max(10, open * 1.5 * middleWeight * wobble + 8);
    const barY = leftY + (rightY - leftY) * share + open * 0.25;    // the bars follow the line between the corners
    drawRoundedRectangle(context, left + step * (bar + 0.5), barY, step * 0.62, height, 6);
    context.fill();
  }
}

function drawScreen(context, look, face, blink, gazeShiftList, barPhase) {
  const [width, height] = SCREEN_PIXELS;
  // 1. The dark glass with faint scan lines.
  const glass = context.createLinearGradient(0, 0, 0, height);
  glass.addColorStop(0, look.screen.glass_top);
  glass.addColorStop(1, look.screen.glass_bottom);
  context.globalCompositeOperation = "source-over";
  context.fillStyle = glass;
  context.fillRect(0, 0, width, height);
  context.fillStyle = "rgba(255, 255, 255, 0.035)";
  for (let line = 0; line < height; line += 8) {
    context.fillRect(0, line, width, 3);
  }

  // 2. The glowing face: eyes slide with the gaze, brows above them, the mouth under them.
  context.save();
  context.shadowColor = look.screen.colour;
  context.shadowBlur = 22;
  const eyeY = height * EYE_HEIGHT_SHARE;
  for (const [index, side] of [[0, 1], [1, -1]]) {
    // the robot's own left eye is on the viewer's right
    const eyeX = width / 2 + side * width * EYE_SPREAD + gazeShiftList[index].x;
    const shiftedY = eyeY + gazeShiftList[index].y;
    drawEye(context, look, face, side, eyeX, shiftedY, blink);
    drawBrow(context, look, face, side, eyeX, shiftedY);
  }
  drawMouth(context, look, face, width / 2, height * MOUTH_HEIGHT_SHARE, barPhase);
  context.restore();

  // 3. Blush under the eyes on a happy face.
  if (face.cheek > 0.05) {
    context.fillStyle = `rgba(${look.screen.blush_rgb}, ${0.55 * Math.min(1, face.cheek)})`;
    for (const side of [1, -1]) {
      context.beginPath();
      context.ellipse(width / 2 + side * width * (EYE_SPREAD + 0.1), eyeY + 82, 44, 20, 0, 0, Math.PI * 2);
      context.fill();
    }
  }
}

// ---------------------------------------------------------------------------------------------------------------
// 2. The head

function buildAntenna(antenna, metalMaterial, topY, xOffset) {
  // a thin rod with a glowing ball, on a pivot at its foot so it can wobble
  const pivot = new THREE.Group();
  pivot.position.set(xOffset, topY, 0);
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.05, antenna.height, 16), metalMaterial);
  rod.position.y = antenna.height / 2;
  const ballMaterial = new THREE.MeshStandardMaterial({color: antenna.ball_colour, emissive: antenna.ball_colour,
                                                       emissiveIntensity: 1.2, roughness: 0.3});
  const ball = new THREE.Mesh(new THREE.SphereGeometry(antenna.ball_radius, 24, 16), ballMaterial);
  ball.position.y = antenna.height + antenna.ball_radius * 0.8;
  const foot = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.14, 0.08, 24), metalMaterial);
  pivot.add(rod, ball, foot);
  return {pivot, ballMaterial};
}

// how far a speaker ear reaches out past the side of the head, in head units (its gap, half its disc, its ring)
const EAR_REACH = 0.06 + 0.08 + 0.13;

function buildEarLight(side, head, metalMaterial, accentMaterial) {
  // a round speaker on each side of the head, with a glowing ring
  const group = new THREE.Group();
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.38, 0.16, 32), metalMaterial);
  disc.rotation.z = Math.PI / 2;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.045, 12, 40), accentMaterial);
  ring.rotation.y = Math.PI / 2;
  ring.position.x = side * 0.085;
  group.add(disc, ring);
  group.position.set(side * (head.width / 2 + 0.06), -0.05, 0);
  return group;
}

export function buildCrest(crest, topY, depth) {
  // A punk crest of glowing fins in a row from the front of the head to the back, tallest in the middle.
  // crest: {count, height, width, colour}; topY: the head's top in head units; depth: its front-to-back size.
  const material = new THREE.MeshStandardMaterial({color: crest.colour, emissive: crest.colour,
                                                   emissiveIntensity: 0.8, roughness: 0.35, metalness: 0.2,
                                                   flatShading: true});
  const group = new THREE.Group();
  for (let index = 0; index < crest.count; index += 1) {
    const share = crest.count === 1 ? 0.5 : index / (crest.count - 1);
    const height = crest.height * (0.65 + 0.35 * Math.sin(share * Math.PI));
    const fin = new THREE.Mesh(new THREE.ConeGeometry(crest.width, height, 4), material);
    fin.scale.x = 0.35;                                   // thin from side to side, like a blade seen from the front
    fin.position.set(0, topY + height / 2, (0.5 - share) * depth * 0.85);
    fin.rotation.x = (0.5 - share) * 0.7;                // the front fins lean forward, the back ones back
    group.add(fin);
  }
  return group;
}

export function buildRobotHead(look) {
  // Builds the head in head units and returns it with a function that sets its face from face numbers, and one that
  // moves the antenna and the lights with the time.
  const head = look.robot_head;
  const metalMaterial = new THREE.MeshStandardMaterial({color: look.metal, metalness: 0.75, roughness: 0.32});
  const trimMaterial = new THREE.MeshStandardMaterial({color: look.trim, metalness: 0.6, roughness: 0.4});
  const accentMaterial = new THREE.MeshStandardMaterial({color: look.screen.colour, emissive: look.screen.colour,
                                                         emissiveIntensity: 0.9, roughness: 0.4});
  const group = new THREE.Group();

  // 1. The metal box (or a round helmet, `shape: "helmet"`) and the dark bezel round the screen. A helmet's screen is a
  //    smaller face plate set into its front.
  const isHelmet = head.shape === "helmet";
  const shellGeometry = isHelmet ? new THREE.SphereGeometry(0.5, 64, 48)
    : new RoundedBoxGeometry(head.width, head.height, head.depth, 6, head.corner);
  const shell = new THREE.Mesh(shellGeometry, metalMaterial);
  if (isHelmet) shell.scale.set(head.width, head.height, head.depth);
  const screenWidth = isHelmet ? head.width * 0.66 : head.width - 2 * SCREEN_INSET;
  const screenHeight = isHelmet ? head.height * 0.5 : head.height - 2 * SCREEN_INSET;
  const frontZ = isHelmet ? head.depth / 2 + 0.04 : head.depth / 2;   // a helmet's plate stands just in front of it
  const bezel = new THREE.Mesh(buildRoundedPlaneGeometry(screenWidth + 0.12, screenHeight + 0.12, 0.26),
                               trimMaterial);
  bezel.position.z = frontZ + SCREEN_LIFT * 0.5;
  group.add(shell, bezel);

  // 2. The screen: a canvas drawn from the face numbers, glowing on its own.
  const screenCanvas = document.createElement("canvas");
  [screenCanvas.width, screenCanvas.height] = SCREEN_PIXELS;
  const screenContext = screenCanvas.getContext("2d");
  const screenTexture = new THREE.CanvasTexture(screenCanvas);
  screenTexture.colorSpace = THREE.SRGBColorSpace;
  screenTexture.anisotropy = 8;
  const screen = new THREE.Mesh(buildRoundedPlaneGeometry(screenWidth, screenHeight, 0.22),
                                new THREE.MeshStandardMaterial({map: screenTexture, emissiveMap: screenTexture,
                                                                emissive: "#ffffff", emissiveIntensity: 0.95,
                                                                roughness: 0.25, metalness: 0}));
  screen.position.z = frontZ + SCREEN_LIFT;
  group.add(screen);

  // 3. Speakers for ears, the antennas, and a little visor ridge on top.
  group.add(buildEarLight(1, head, metalMaterial, accentMaterial), buildEarLight(-1, head, metalMaterial, accentMaterial));
  const antennaList = [];
  const count = look.antenna.count;
  for (let index = 0; index < count; index += 1) {
    const xOffset = count === 1 ? 0 : (index === 0 ? -1 : 1) * head.width * 0.28;
    const antenna = buildAntenna(look.antenna, metalMaterial, head.height / 2 - 0.02, xOffset);
    antenna.pivot.rotation.z = count === 1 ? 0 : (index === 0 ? 1 : -1) * 0.25;
    antenna.restRoll = antenna.pivot.rotation.z;
    group.add(antenna.pivot);
    antennaList.push(antenna);
  }
  if (look.crest) {
    group.add(buildCrest(look.crest, head.height / 2 - 0.05, head.depth));
  }
  group.traverse((part) => {
    if (part.isMesh) {
      part.castShadow = true;
      part.receiveShadow = true;
    }
  });
  screen.castShadow = false;
  screen.receiveShadow = false;

  // the eyes' centres in head units, the robot's own left first, as the face kit gives them
  const eyeY = screenHeight / 2 - screenHeight * EYE_HEIGHT_SHARE;
  const eyeCentreList = [new THREE.Vector3(screenWidth * EYE_SPREAD, eyeY, frontZ),
                         new THREE.Vector3(-screenWidth * EYE_SPREAD, eyeY, frontZ)];
  let lastScreenKey = "";
  let barPhase = 0;

  function setFace(face, blink, gazeTargetLocalList) {
    // face: the face numbers; blink: 0 open to 1 shut; gazeTargetLocalList: for each eye, the point it looks at, in
    // head units of this head. The eyes slide on the screen toward where they look.
    const gazeShiftList = eyeCentreList.map((centre, index) => {
      const local = gazeTargetLocalList[index].clone().sub(centre);
      const yaw = THREE.MathUtils.clamp(Math.atan2(local.x, local.z), -0.6, 0.6);
      const pitch = THREE.MathUtils.clamp(Math.atan2(local.y, Math.hypot(local.x, local.z)), -0.4, 0.4);
      // the robot's own left (+x) is the viewer's right on the canvas
      return {x: Math.round(-yaw / 0.6 * GAZE_SHIFT_PX), y: Math.round(-pitch / 0.4 * GAZE_SHIFT_PX * 0.6)};
    });
    const screenKey = [...Object.values(face).map((value) => value.toFixed(3)), blink.toFixed(2),
                       ...gazeShiftList.flatMap((shift) => [shift.x, shift.y]),
                       face.mouthOpen > 0.013 ? barPhase.toFixed(2) : ""].join(",");
    if (screenKey !== lastScreenKey) {
      drawScreen(screenContext, look, face, blink, gazeShiftList, barPhase);
      screenTexture.needsUpdate = true;
      lastScreenKey = screenKey;
    }
  }

  function setTime(time) {
    // the antenna wobbles on its foot and its ball pulses; the sound bars of a talking mouth move with the time
    barPhase = time * 6;
    antennaList.forEach((antenna, index) => {
      antenna.pivot.rotation.z = antenna.restRoll + 0.16 * Math.sin(time * 7.1 + index * 1.9)
                                 + 0.05 * Math.sin(time * 15.3 + index);
      antenna.pivot.rotation.x = 0.1 * Math.sin(time * 5.3 + index * 0.7);
      antenna.ballMaterial.emissiveIntensity = 0.8 + 0.6 * (0.5 + 0.5 * Math.sin(time * 6.2 + index * 2.1));
    });
    accentMaterial.emissiveIntensity = 0.6 + 0.4 * (0.5 + 0.5 * Math.sin(time * 4.4));
  }

  // the box a hand must stay out of reaches past the speaker ears on both sides
  return {group, setFace, setTime, eyeCentreList, shape: {...head, width: head.width + 2 * EAR_REACH}};
}
