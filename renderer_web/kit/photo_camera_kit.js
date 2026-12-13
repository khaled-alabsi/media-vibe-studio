// The camera over one photo, for the templates that move through a photo as if it were filmed (`spotlight_photo`, `footage_mix`):
// where the photo stands in an area for a scale and a wanted middle, never so far that its edge shows, and the even-paced
// glide a footage move uses, which never stands still at its ends.
(function () {
  const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
  const smoothstep = (share) => {
    const value = clamp(share, 0, 1);
    return value * value * (3 - 2 * value);
  };

  // The photo's place on one axis: the wanted middle (`middleShare` of the photo) in the area's middle, held back so the
  // photo's edge never shows when it is larger than the area; a photo smaller than the area stands in its middle.
  function placeAxis(areaSize, shownSize, middleShare) {
    const wanted = areaSize / 2 - middleShare * shownSize;
    return shownSize >= areaSize ? clamp(wanted, areaSize - shownSize, 0) : (areaSize - shownSize) / 2;
  }

  // The photo of `photoWidth` x `photoHeight` drawn at `scale` screen pixels per photo pixel, its point (`middleX`, `middleY`,
  // shares of the photo) brought as near the area's middle as its edges allow: {left, top, width, height} in the area's pixels.
  function placePhoto({photoWidth, photoHeight, scale, middleX, middleY, areaWidth, areaHeight}) {
    const width = photoWidth * scale;
    const height = photoHeight * scale;
    return {left: placeAxis(areaWidth, width, middleX), top: placeAxis(areaHeight, height, middleY), width, height};
  }

  // A footage move's share of its way at `share` of its time: half an even pace, half eased, so it starts and ends gently but
  // never stops; a camera that eases to a full stop reads as a still photo.
  function glideEvenly(share) {
    const value = clamp(share, 0, 1);
    return 0.5 * value + 0.5 * smoothstep(value);
  }

  window.PhotoCameraKit = {placeAxis, placePhoto, glideEvenly};
})();
