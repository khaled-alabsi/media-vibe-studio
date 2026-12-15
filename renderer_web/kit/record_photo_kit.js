// The photo of a real vinyl record that the singer templates (`record_label`, `record_crate`) show as their record: the owner asked
// for a real record in place of a drawn disc. The photo stands on white, so the element is cut to the record's outline.
// Its credit is in assets/template-pictures/credits.json.
(function () {
  // measured on the photo, in its pixels: the box round the record, and the middle of its paper label (the record is seen a little
  // from the side, so its right rim is thicker and the label's middle is not the box's middle)
  const PHOTO = {url: "../../assets/template-pictures/record/vinyl-lp-1920.jpg", size: 1920,
                 record: {left: 147, top: 136, width: 1621, height: 1660}, labelMiddle: {x: 926.5, y: 966.5}, labelRadius: 275};
  const RIM_INSET_PX = 2;   // the cut runs this far inside the record's outline, so no white of the photo's background shows

  // Makes a square element of `sizePx` show the record, which fills its height. Returns where the label's middle stands and how wide the
  // photo's own label is, each as a share of the element's size, for a template that prints its own label over it.
  function showRecord(element, sizePx) {
    const scale = sizePx / PHOTO.record.height;
    const shownWidth = PHOTO.record.width * scale;
    const left = (sizePx - shownWidth) / 2 - PHOTO.record.left * scale;
    const top = -PHOTO.record.top * scale;
    Object.assign(element.style, {
      backgroundImage: `url("${PHOTO.url}")`, backgroundRepeat: "no-repeat",
      backgroundSize: `${PHOTO.size * scale}px ${PHOTO.size * scale}px`, backgroundPosition: `${left}px ${top}px`,
      clipPath: `ellipse(${shownWidth / 2 - RIM_INSET_PX}px ${sizePx / 2 - RIM_INSET_PX}px at 50% 50%)`,
    });

    return {labelMiddleX: (left + PHOTO.labelMiddle.x * scale) / sizePx, labelMiddleY: (top + PHOTO.labelMiddle.y * scale) / sizePx,
            labelShare: 2 * PHOTO.labelRadius * scale / sizePx};
  }

  // resolves once the photo is loaded, so the first frame already shows it
  function loadPhoto() {
    const image = new Image();
    image.src = PHOTO.url;

    return image.decode();
  }

  window.RecordPhotoKit = {showRecord, loadPhoto};
})();
