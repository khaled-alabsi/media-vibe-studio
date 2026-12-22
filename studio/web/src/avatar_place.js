// Where the face stands over the live view: at the place the finished video lays it, which the server hands over for each kind of video
// (`avatarPlaces` of the catalogue's kinds: size, then corner, then [left, top, side] in the kind's own pixels).

// Give me the avatar's circle in frame pixels, {left, top, size}, or null for none. `kind` is the project's kind in the catalogue. A face is
// always round, so its width and height are one size.
export function placeAvatar(avatar, kind, resolution) {
  if (!avatar || avatar.shape === "none") {
    return null;
  }
  const [left, top, side] = kind.avatarPlaces[avatar.size || "small"][avatar.corner || kind.avatar.corner];
  const scale = resolution[0] / kind.resolution[0];
  return {left: Math.round(left * scale), top: Math.round(top * scale), size: Math.round(side * scale)};
}
