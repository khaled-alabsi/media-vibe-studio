// The look of a singer video's words, by the singer's kind of music: the owner asked that the text is "dynamic depending on the
// character ... if it's hard metals, it would be like another font, maybe with some skulls on it ... depends on which kind of music".
// A look names the font of the big words, whether they are set in capitals, how large they are against the rock look (fonts of one
// point size differ in how large they read), their colour, the colour of the small line and the ornament, and the ornament itself.
// The fonts are loaded by music_looks.css.
(function () {
  // each ornament is drawn in a box of 100 x 100 and filled with the look's ornament colour
  const ORNAMENT_SHAPES = {
    bar: '<rect x="42" y="4" width="16" height="92" rx="2"/>',
    skull: '<path fill-rule="evenodd" d="M50 6C26 6 10 23 10 44c0 12 5 21 13 27v13c0 3 2 5 5 5h6V78h6v11h8V78h4v11h8V78h6v11h6c3 0 5-2 5-5V71c8-6 13-15 13-27C90 23 74 6 50 6z'
           + 'M34 36c7 0 12 5 12 11s-5 11-12 11-12-5-12-11 5-11 12-11zM66 36c7 0 12 5 12 11s-5 11-12 11-12-5-12-11 5-11 12-11zM50 56l6 12H44z"/>',
    star: '<path d="M50 4l12 31 33 2-26 21 9 33-28-19-28 19 9-33L5 37l33-2z"/>',
    diamond: '<path d="M50 4l26 46-26 46-26-46z"/>',
    heart: '<path d="M50 90C20 68 6 52 6 34 6 20 17 10 29 10c9 0 17 5 21 13 4-8 12-13 21-13 12 0 23 10 23 24 0 18-14 34-44 56z"/>',
  };
  const PALE = "#f6f2ea";
  const LOOKS = {
    rock:    {font: "Bebas Neue", capitals: true, sizeShare: 1.22, spacing: "0.02em", colour: PALE, markColour: null, ornament: "bar"},
    metal:   {font: "Metal Mania", capitals: true, sizeShare: 1.0, spacing: "0.03em", colour: "#e4e1da", markColour: "#b3121d", ornament: "skull"},
    pop:     {font: "Pacifico", capitals: false, sizeShare: 0.98, spacing: "0", colour: "#ffffff", markColour: "#ff4fa3", ornament: "heart"},
    soul:    {font: "Limelight", capitals: true, sizeShare: 0.9, spacing: "0.02em", colour: "#f4ead2", markColour: "#d9643a", ornament: "diamond"},
    country: {font: "Rye", capitals: true, sizeShare: 0.9, spacing: "0.01em", colour: "#f1e3c8", markColour: "#c8742c", ornament: "star"},
    hiphop:  {font: "Bungee", capitals: true, sizeShare: 0.8, spacing: "0", colour: "#ffffff", markColour: "#ffd21f", ornament: "bar"},
  };

  // The look of one kind of music; a kind no look is made for is refused, so a video never falls back to another kind's look unseen.
  // `accent` is the style's accent colour, which a look with no mark colour of its own takes.
  function findLook(genre, accent) {
    const look = LOOKS[genre || "rock"];
    if (!look) {
      throw new Error(`no look for the kind of music "${genre}"; the kinds are ${Object.keys(LOOKS).join(", ")}`);
    }

    return {...look, markColour: look.markColour || accent,
            ornamentSvg: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" fill="${look.markColour || accent}">${ORNAMENT_SHAPES[look.ornament]}</svg>`};
  }

  window.MusicLookKit = {findLook, genreList: Object.keys(LOOKS)};
})();
