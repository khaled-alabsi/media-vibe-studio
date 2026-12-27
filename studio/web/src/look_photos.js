// How the content of the photo tools is read and written, so a scene keeps its photos, names and years when it takes another look of the same
// job: somebody's works, a life in pictures, a place on a photo, somebody's words, who it is, and the memorials. Each look here is
// {job, read(data, scene), write(entry, content), settings}: `read` gives the job's content, `write` gives {data, events} or null when the content lacks what
// the look cannot do without, and `settings` are the look's own boxes that keep the example's value.
import {placeOneByOne, withoutEmpty, writeItems} from "./look_lists.js";
import {buildStartPlace, findPlaceKeys} from "./photo_place.js";

const NEW_WORDS = "New";                         // what a name a person has still to write says, as "+ Add" writes it
const NO_PICTURE = "";                           // a picture still to choose: the page draws "Choose a picture" there

const listLimits = (entry, key) => entry.dataSchema.properties[key];

// Give me the year in the text or number, as a number, or undefined.
function readYear(year) {
  const found = /\d{4}/.exec(String(year ?? ""));
  return found ? Number(found[0]) : undefined;
}

const sayYear = (year) => (year === undefined ? undefined : String(year));

// ---- somebody's works: {items: [{id, label, work, year, src, focus}], genre, artist, photo} ----

const readWorks = (key, readItem) => (data) => ({
  items: data[key].map((one) => ({id: one.id, ...readItem(one)})), genre: data.genre, artist: data.artist, photo: data.photo, photoFocus: data.photo_focus,
});

const nameWork = (item) => item.work || item.label || NEW_WORDS;

// Every work of these looks is shown by one action that names it.
function writeWorks(key, action, makeFields, {makeSpare = null, isYearNeeded = false, more = () => ({}), closing = []} = {}) {
  return (entry, content) => {
    const items = isYearNeeded ? content.items.filter((item) => item.year !== undefined && item.year !== "") : content.items;
    const limits = listLimits(entry, key);
    if (items.length < (makeSpare ? 1 : limits.minItems ?? 1)) {
      return null;
    }
    const list = writeItems(limits, items, makeFields, makeSpare);
    const events = placeOneByOne(list, items, (one) => [{action, targets: [one.id]}]);
    events[events.length - 1].push(...closing);
    return {data: {...withoutEmpty(more(content, entry)), [key]: list}, events};
  };
}

const recordFields = (item) => ({title: nameWork(item), year: readYear(item.year)});
const keepGenre = (content, entry) => ({genre: content.genre ?? entry.example.data.genre});
const hasYearNumber = (write) => (entry, content) => write(entry, {...content, items: content.items.filter((item) => readYear(item.year) !== undefined)});

const WORKS = {
  lobby_wall: {
    read: readWorks("frames", (one) => ({label: one.role, year: one.year, src: one.src, focus: one.focus_y, focusAcross: one.focus_x})),
    write: writeWorks("frames", "light", (item, at) => ({src: item.src ?? NO_PICTURE, role: item.label || nameWork(item), year: sayYear(item.year), number: at + 1,
                                                        focus_x: item.focusAcross, focus_y: item.focus}),
                      {makeSpare: (at) => ({src: NO_PICTURE, role: NEW_WORDS, number: at + 1})}),
  },
  video_shelf: {
    read: readWorks("boxes", (one) => ({label: one.title, year: one.year, src: one.src, focus: one.focus_y, focusAcross: one.focus_x})),
    write: writeWorks("boxes", "tip", (item) => ({src: item.src ?? NO_PICTURE, title: nameWork(item), year: sayYear(item.year), focus_x: item.focusAcross, focus_y: item.focus}),
                      {makeSpare: () => ({src: NO_PICTURE, title: NEW_WORDS})}),
    settings: ["filler_tapes"],
  },
  film_archive: {
    read: readWorks("cans", (one) => ({label: one.name, year: one.year, src: one.photo, focus: one.focus})),
    write: writeWorks("cans", "visit", (item) => ({name: nameWork(item), year: sayYear(item.year), photo: item.src, focus: item.focus}),
                      {isYearNeeded: true, more: (content) => ({photo: content.photo, photo_focus: content.photoFocus})}),
  },
  film_cans: {
    read: readWorks("cans", (one) => ({label: one.role, work: one.work, year: one.year, src: one.src, focus: one.focus})),
    write: writeWorks("cans", "open", (item) => ({role: item.label || nameWork(item), work: item.work, year: sayYear(item.year), src: item.src ?? NO_PICTURE, focus: item.focus}),
                      {isYearNeeded: true}),
    settings: ["lid"],
  },
  record_crate: {
    read: readWorks("records", (one) => ({label: one.title, year: one.year})),
    write: hasYearNumber(writeWorks("records", "pull", recordFields, {more: keepGenre})),
  },
  gold_disc_wall: {
    read: readWorks("records", (one) => ({label: one.title, year: one.year})),
    write: hasYearNumber(writeWorks("records", "award", recordFields,
                                    {more: (content, entry) => ({...keepGenre(content, entry), artist: content.artist || NEW_WORDS})})),
  },
  poster_wall: {
    read: readWorks("posters", (one) => ({label: one.title, year: one.year, src: one.src, foot: one.foot})),
    write: (entry, content) => {
      const posters = writeItems(listLimits(entry, "posters"), content.items, (item) => ({src: item.src ?? NO_PICTURE, title: nameWork(item), year: readYear(item.year), foot: item.foot}),
                                 () => ({src: NO_PICTURE, title: NEW_WORDS}));
      const events = placeOneByOne(posters, content.items, (one) => ["paste", "title", ...(one.foot ? ["foot"] : [])].map((action) => ({action, targets: [one.id]})));
      events[events.length - 1].push({action: "whole", targets: []});
      return {data: {...keepGenre(content, entry), posters}, events};
    },
  },
  sound_wave: {
    read: readWorks("songs", (one) => ({label: one.title, year: one.year, src: one.src, foot: one.foot})),
    write: (entry, content) => {
      const songs = writeItems(listLimits(entry, "songs"), content.items, (item) => ({src: item.src ?? NO_PICTURE, title: nameWork(item), year: readYear(item.year), foot: item.foot}),
                               () => ({src: NO_PICTURE, title: NEW_WORDS}));
      return {data: {songs}, events: placeOneByOne(songs, content.items, (one) => ["show", "title", ...(one.foot ? ["foot"] : [])].map((action) => ({action, targets: [one.id]})))};
    },
  },
  sea_prints: {
    // the smaller line under a print holds a year or a few words
    read: readWorks("prints", (one) => ({label: one.title, src: one.src, ...(/^\d{4}$/.test(one.foot ?? "") ? {year: Number(one.foot)} : {foot: one.foot})})),
    write: (entry, content) => {
      const prints = writeItems(listLimits(entry, "prints"), content.items, (item) => ({src: item.src ?? NO_PICTURE, title: nameWork(item), foot: item.foot ?? sayYear(readYear(item.year))}),
                                () => ({src: NO_PICTURE, title: NEW_WORDS}));
      return {data: {prints}, events: placeOneByOne(prints, content.items, (one) => ["show", "title", ...(one.foot ? ["foot"] : [])].map((action) => ({action, targets: [one.id]})))};
    },
  },
};

// ---- a life in pictures: {items: [{id, src, year, label}], genre} ----

const readLife = (key, readItem = () => ({})) => (data) => ({items: data[key].map((one) => ({id: one.id, src: one.src, ...readItem(one)})), genre: data.genre});

const sparePicture = () => ({src: NO_PICTURE});

// A look that shows each event with its year as a number, in time order; its first photo stands there from the start.
function writeYears(entry, content, {isFirstShown = false, closing = []} = {}) {
  const items = content.items.map((item) => ({...item, year: readYear(item.year)})).filter((item) => item.year !== undefined).sort((one, other) => one.year - other.year);
  const limits = listLimits(entry, "frames");
  if (items.length < limits.minItems) {
    return null;
  }
  const frames = writeItems(limits, items, (item) => ({src: item.src, year: item.year, caption: item.label}));
  const events = placeOneByOne(frames, items, (one, at) => [...(at > 0 || isFirstShown ? [{action: "show", targets: [one.id]}] : []),
                                                           ...(one.caption ? [{action: "caption", targets: [one.id]}] : [])]);
  events[events.length - 1].push(...closing);
  return {data: {frames}, events};
}

// The poster tools and the sound tools with one photo after the other differ only in how a photo gives way to the next. The first photo stands from
// the start; its `show` gives the first animation the action every scene needs there. Only the posters choose their letters by the kind of music.
const PHOTO_RUN = {
  read: readLife("photos", (one) => ({year: one.year, label: one.place})),
  write: (entry, content) => {
    const photos = writeItems(listLimits(entry, "photos"), content.items, (item) => ({src: item.src, place: item.label, year: readYear(item.year)}), sparePicture);
    const events = placeOneByOne(photos, content.items, (one) => ["show", ...(one.place ? ["place"] : []), ...(one.year ? ["year"] : [])]
      .map((action) => ({action, targets: [one.id]})));
    return {data: {...(entry.dataSchema.properties.genre ? keepGenre(content, entry) : {}), photos}, events};
  },
};

// The cloth shows a photo's year and its name or place as two stitched things, each at its own action; what the thread draws stays behind.
const CLOTH_YEAR_Y = 0.6;
const CLOTH_LABEL_Y = 0.72;
const sayStitched = (photo, isYear) => (photo.items || []).find((item) => item.text && /^\d{4}$/.test(item.text) === isYear)?.text;
const CLOTH_RUN = {
  read: readLife("photos", (one) => ({year: sayStitched(one, true), label: sayStitched(one, false)})),
  write: (entry, content) => {
    const photos = writeItems(listLimits(entry, "photos"), content.items, (item) => ({src: item.src}), sparePicture).map((photo, at) => {
      const {year, label} = content.items[at] ?? {};
      const items = [[sayYear(readYear(year)), CLOTH_YEAR_Y], [label, CLOTH_LABEL_Y]].filter(([text]) => text)
        .map(([text, y], number) => ({id: `words-${at + 1}-${number + 1}`, kind: "stitched", text, y}));
      return items.length ? {...photo, items} : photo;
    });
    const events = placeOneByOne(photos, content.items, (one) => [{action: "show", targets: [one.id]}, ...(one.items || []).map((item) => ({action: "sew", targets: [item.id]}))]);
    return {data: {photos}, events};
  },
};

// The book prints the year and the place of a photo as the words of its page.
const BOOK_RUN = {
  read: readLife("pages", (one) => ({label: one.text, src: one.src ?? NO_PICTURE})),            // a page may hold words alone
  write: (entry, content) => {
    const pages = writeItems(listLimits(entry, "pages"), content.items, (item) => ({src: item.src, text: [item.label, item.year].filter(Boolean).join(", ")}), sparePicture);
    return {data: {pages}, events: placeOneByOne(pages, content.items, (one) => [{action: "turn", targets: [one.id]}])};
  },
};

// The cards show the photos alone, dealt one after the other; ranks, suits and what a card does stay with the look.
const CARD_RUN = {
  read: readLife("cards", (one) => ({src: one.src ?? NO_PICTURE})),                              // a card may be empty
  write: (entry, content) => {
    const cards = writeItems(listLimits(entry, "cards"), content.items, (item) => ({src: item.src}), sparePicture);
    return {data: {cards}, events: placeOneByOne(cards, content.items, (one) => [{action: "deal", targets: [one.id]}])};
  },
};

// The gramophone shows the photos alone, each on a record's sleeve; a telegram and the record's stops stay with the look, and its label takes the
// example's words until the person writes the record the video plays.
const GRAMOPHONE_RUN = {
  read: (data) => ({items: (data.things || []).filter((one) => one.kind === "photo").map(({id, src}) => ({id, src}))}),
  write: (entry, content) => {
    const things = writeItems(listLimits(entry, "things"), content.items, (item) => ({kind: "photo", src: item.src ?? NO_PICTURE}), () => ({kind: "photo", ...sparePicture()}));
    return {data: {record: entry.example.data.record, things}, events: placeOneByOne(things, content.items, (one) => [{action: "place", targets: [one.id]}])};
  },
};

// The comic look, the jewel case look and the pop-up book look tell a life with the same data: events with years that end on the whole page
// or necklace, a run of roles with no words, and photos with a name.
const YEARS_THEN_WHOLE = {
  read: readLife("frames", (one) => ({year: one.year, label: one.caption})),
  write: (entry, content) => writeYears(entry, content, {isFirstShown: true, closing: [{action: "whole", targets: []}]}),
};
// The night train's stations and the highway's billboards take an event without a year too: it has no year's sign.
const STATIONS = {
  read: readLife("frames", (one) => ({year: one.year, label: one.caption})),
  write: (entry, {items}) => {
    const frames = writeItems(listLimits(entry, "frames"), items, (item) => ({src: item.src, year: readYear(item.year), caption: item.label}), sparePicture);
    return {data: {frames}, events: placeOneByOne(frames, items, (one) => [{action: "show", targets: [one.id]}, ...(one.caption ? [{action: "caption", targets: [one.id]}] : [])])};
  },
};
const ROLES_RUN = {
  read: readLife("frames"),
  write: (entry, {items}) => ({data: {frames: writeItems(listLimits(entry, "frames"), items, (item) => ({src: item.src}), sparePicture)}, events: [[{action: "run", targets: []}]]}),
};
// A road sign holds a picture or one of the tool's own things, which no other look can draw: those signs are left out.
const SIGNS_RUN = {
  ...ROLES_RUN,
  read: ({frames}) => ({...ROLES_RUN.read({frames: frames.filter((one) => one.src)}), skippedNames: frames.filter((one) => !one.src).map((one) => one.id)}),
};
const NAMED_PHOTOS = {
  read: readLife("photos", (one) => ({label: one.caption})),
  write: (entry, {items}) => {
    const photos = writeItems(listLimits(entry, "photos"), items, (item) => ({src: item.src, caption: item.label}), sparePicture);
    return {data: {photos}, events: placeOneByOne(photos, items, (one) => [{action: "show", targets: [one.id]}, ...(one.caption ? [{action: "caption", targets: [one.id]}] : [])])};
  },
};

// The openings that write a song and a name under each portrait.
const NAMED_PORTRAITS = {
  read: readLife("photos", (one) => ({label: one.name ?? one.song})),
  write: (entry, {items}) => {
    const photos = writeItems(listLimits(entry, "photos"), items, (item) => ({src: item.src, name: item.label}), sparePicture);
    return {data: {photos}, events: placeOneByOne(photos, items, (one) => [{action: "show", targets: [one.id]}, ...(one.name ? [{action: "name", targets: [one.id]}] : [])])};
  },
};

const LIFE = {
  comic_page: YEARS_THEN_WHOLE,
  comic_roles: ROLES_RUN,
  comic_photo: NAMED_PHOTOS,
  jewel_necklace: YEARS_THEN_WHOLE,
  jewel_roles: ROLES_RUN,
  jewel_photo: NAMED_PHOTOS,
  popup_life: YEARS_THEN_WHOLE,
  popup_roles: ROLES_RUN,
  popup_photo: NAMED_PHOTOS,
  train_life: STATIONS,
  train_roles: ROLES_RUN,
  train_photo: NAMED_PHOTOS,
  highway_life: STATIONS,
  highway_roles: SIGNS_RUN,
  highway_photo: NAMED_PHOTOS,
  role_run: ROLES_RUN,
  thread_cloth: CLOTH_RUN,
  book_pages: BOOK_RUN,
  card_table: CARD_RUN,
  gramophone_table: GRAMOPHONE_RUN,
  poster_fold: PHOTO_RUN,
  poster_tear: PHOTO_RUN,
  poster_column: PHOTO_RUN,
  sound_rings: PHOTO_RUN,
  sound_string: PHOTO_RUN,
  sound_bars: NAMED_PORTRAITS,
  sea_shore: NAMED_PORTRAITS,
  sea_steps: PHOTO_RUN,
  sea_dawn: PHOTO_RUN,
  march_walk: PHOTO_RUN,
  film_reel: {
    read: readLife("frames", (one) => ({year: one.year, label: one.caption, keep: one.keep})),
    write: (entry, {items}) => {
      const frames = writeItems(listLimits(entry, "frames"), items, (item) => ({src: item.src, year: sayYear(item.year), caption: item.label, keep: item.keep}));
      return {data: {frames}, events: placeOneByOne(frames, items, (one) => [{action: "roll", targets: [one.id]},
                                                                           ...(one.caption ? [{action: "caption", targets: [one.id]}] : [])])};
    },
  },
  year_ruler: {
    read: readLife("frames", (one) => ({year: one.year, label: one.caption})),
    write: (entry, content) => writeYears(entry, content),
  },
  tour_photos: {
    read: readLife("stops", (one) => ({year: one.year, label: one.place})),
    write: (entry, content) => {
      const [{from, to}] = entry.example.data.stops;
      const stops = writeItems(listLimits(entry, "stops"), content.items, (item) => ({src: item.src, year: readYear(item.year), place: item.label, from, to}),
                               () => ({src: NO_PICTURE, from, to}));
      return {data: {genre: content.genre ?? entry.example.data.genre, stops}, events: placeOneByOne(stops, content.items, (one) => [{action: "stop", targets: [one.id]}])};
    },
  },
  sketch_strip: {
    read: readLife("sketches"),
    write: (entry, {items}) => {
      const sketches = writeItems(listLimits(entry, "sketches"), items, (item) => ({src: item.src}), sparePicture);
      return {data: {sketches}, events: [[{action: "run", targets: [sketches[sketches.length - 1].id]}]]};
    },
    settings: ["look", "old_film"],
  },
};

// ---- a place on a photo: {src, photos, items: [{id, label, role, box, isPerson}]} ----

const readBox = ({x, y, w, h}) => ({x, y, w, h});

const readSpots = (data) => ({src: data.src, photos: data.photos, items: (data.spots || []).map((spot) => (
  {id: spot.id, label: spot.note, box: readBox(spot), isPerson: Boolean(spot.person)}))});

// A look that shows one photo takes the scene's first one, with the places that are marked while it is on the screen.
function keepFirstPhoto({src, photos, items}) {
  if (!photos?.length) {
    return {src, items};
  }
  const nextStart = photos[1]?.from_animation ?? Infinity;
  return {src: photos[0].src, items: items.filter((item) => (item.at ?? 0) + 1 < nextStart)};
}

// The two looks with places take the photos as they are; the actions keep to the animations their photo is shown in.
function writeSpots(openingAction, makeEvents, makePhoto) {
  return (entry, {src, photos, items}) => {
    const spots = writeItems(listLimits(entry, "spots"), items, (item) => ({...item.box, person: item.isPerson || undefined, note: item.label}));
    const events = placeOneByOne(spots, items, makeEvents, {opening: [[{action: openingAction, targets: []}]], isAfterOpening: true});
    while (events.length < (photos?.at(-1)?.from_animation ?? 0)) {
      events.push([]);
    }
    return {data: {...(photos?.length ? {photos: photos.map(makePhoto)} : {src: src ?? NO_PICTURE}), ...(spots.length ? {spots} : {})}, events};
  };
}

const PHOTO_PLACES = {
  spotlight_photo: {
    read: readSpots,
    write: writeSpots("light_up", (spot) => [{action: "focus", targets: [spot.id]}, ...(spot.note ? [{action: "label", targets: [spot.id]}] : [])],
                      ({src, from_animation: start}) => ({src, from_animation: start})),
  },
  brush_photo: {
    read: readSpots,
    write: writeSpots("paint_in", (spot, at) => [{action: at === 0 && spot.person ? "circle" : "underline", targets: [spot.id]},      // one circle at most in a video
                                                 ...(spot.note ? [{action: "scribble_note", targets: [spot.id]}] : [])],
                      ({src, from_animation: start}) => ({src, from_animation: start})),
  },
  face_tour: {
    read: (data) => ({src: data.src, items: data.faces.map((face) => ({id: face.id, label: face.name, role: face.role, box: readBox(face), isPerson: true}))}),
    write: (entry, content) => {
      const {src, items} = keepFirstPhoto(content);
      const personList = items.filter((item) => item.isPerson);
      if (personList.length === 0) {
        return null;
      }
      const faces = writeItems(listLimits(entry, "faces"), personList, (item) => ({name: item.label || NEW_WORDS, role: item.role, ...item.box}));
      return {data: {src: src ?? NO_PICTURE, faces}, events: placeOneByOne(faces, personList, (face) => [{action: "visit", targets: [face.id]}])};
    },
  },
  depth_photo: {
    read: (data) => ({src: data.src, items: [{id: "face", box: readBox(data.face), isPerson: true}]}),
    write: (entry, content) => {
      const {src, items} = keepFirstPhoto(content);
      const person = items.find((item) => item.isPerson);
      return person ? {data: {src: src ?? NO_PICTURE, face: person.box}, events: [[{action: "pop", targets: []}]]} : null;
    },
  },
};

// ---- one photo of a person with words: the photo and its face are the same boxes in each of these ----

const readFace = (data) => ({src: data.src, face: data.face});
const writeFace = ({src, face}) => ({src, face});

// a balloon, a locket or a paper card finds the face by itself and holds the words alone
const QUOTE_ON_PHOTO = {
  read: (data) => ({src: data.src, items: [], words: data.text}),
  write: (entry, content) => ({data: {src: content.src, text: content.words}, events: null}),
};

const WORDS = {
  comic_quote: QUOTE_ON_PHOTO,
  jewel_quote: QUOTE_ON_PHOTO,
  popup_quote: QUOTE_ON_PHOTO,
  train_quote: QUOTE_ON_PHOTO,
  highway_quote: QUOTE_ON_PHOTO,
  transcript_quote: {
    read: (data) => ({...readFace(data), items: [], words: data.words}),
    write: (entry, content) => ({data: {...withoutEmpty(writeFace(content)), words: content.words}, events: null}),      // a photo without a face has no frame here
    settings: ["still"],
  },
  clipping_photo: {
    read: (data) => ({...readFace(data), items: [], words: data.quote}),
    write: (entry, content) => {
      const faceSchema = entry.dataSchema.properties.face;
      const face = content.face ?? buildStartPlace(faceSchema, findPlaceKeys(faceSchema));
      return {data: {src: content.src, face, paper: entry.example.data.paper, quote: content.words}, events: null};      // the form lists the paper as still from the example
    },
  },
  poster_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words, who: data.who}),
    write: (entry, content) => ({data: {src: content.src, words: content.words, who: content.who || NEW_WORDS}, events: null}),
    settings: ["genre", "paper"],
  },
  thread_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["still"],
  },
  book_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["title", "still"],
  },
  card_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["rank", "suit", "still"],
  },
  gramophone_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words, record: entry.example.data.record}, events: null}),
    settings: ["record", "still"],
  },
  boardgame_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words, board: entry.example.data.board}, events: null}),
    settings: ["board", "still"],
  },
  medal_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["still"],
  },
  hands_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["still"],
  },
  workshop_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["motorcycle", "still"],
  },
  verse_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["still"],
  },
  wardrobe_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["still"],
  },
  musicbox_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words}),
    write: (entry, content) => ({data: {src: content.src, words: content.words}, events: null}),
    settings: ["still"],
  },
  sound_quote: {
    read: (data) => ({src: data.src, items: [], words: data.words, who: data.who}),
    write: (entry, content) => ({data: {src: content.src, words: content.words, who: content.who || NEW_WORDS}, events: null}),
    settings: ["page"],
  },
  sea_sand: {
    read: (data) => ({src: data.src, items: [], words: data.words, who: data.who}),
    write: (entry, content) => ({data: {src: content.src, words: content.words, who: content.who || NEW_WORDS}, events: null}),
  },
  march_quote: {
    read: (data) => ({src: data.src, items: [], words: data.lines.join(" "), who: data.who}),
    write: (entry, content) => ({data: {src: content.src, lines: cutIntoSigns(content.words, entry.dataSchema.properties.lines), who: content.who || NEW_WORDS}, events: null}),
  },
  sheet_quote: {
    read: (data) => ({src: data.src, items: [], words: data.lines.join(" "), who: data.who}),
    write: (entry, content) => ({data: {src: content.src, lines: cutIntoSigns(content.words, entry.dataSchema.properties.lines), who: content.who || NEW_WORDS}, events: null}),
  },
  cell_quote: {
    read: (data) => ({src: data.src, items: [], words: data.lines.join(" "), who: data.who}),
    write: (entry, content) => ({data: {src: content.src, lines: cutIntoSigns(content.words, entry.dataSchema.properties.lines), who: content.who || NEW_WORDS}, events: null}),
  },
  recital_quote: {
    read: (data) => ({src: data.src, items: [], words: data.lines.join(" ")}),
    write: (entry, content) => ({data: {src: content.src, lines: cutIntoSigns(content.words, entry.dataSchema.properties.lines)}, events: null}),
  },
  hall_quote: {
    read: (data) => ({src: data.src, items: [], words: data.lines.join(" ")}),
    write: (entry, content) => ({data: {src: content.src, lines: cutIntoSigns(content.words, entry.dataSchema.properties.lines)}, events: null}),
  },
};
// a quotation cut into as few signs of even length as hold it, at most as many as the tool takes; the user moves a word on where a breath falls elsewhere
function cutIntoSigns(words, {maxItems, items: {maxLength}}) {
  const wordList = words.split(/\s+/).filter(Boolean);
  for (let most = Math.min(16, maxLength); ; most += 1) {
    const lineList = [];
    for (const word of wordList) {
      const longer = `${lineList.at(-1)} ${word}`;
      if (lineList.length && longer.length <= most) {
        lineList[lineList.length - 1] = longer;
      } else {
        lineList.push(word);
      }
    }
    if (lineList.length <= maxItems) {
      return lineList;
    }
  }
}

// an opening that finds the face by itself brings no box: the next look starts with one the user moves onto the face
const writeFaceOrStart = (entry, {src, face}) => {
  const faceSchema = entry.dataSchema.properties.face;
  return {src, face: face ?? buildStartPlace(faceSchema, findPlaceKeys(faceSchema))};
};
const WHO = {
  set_take: {
    read: (data) => {
      const name = data.rows.find((row) => row.big) || data.rows[data.rows.length - 1];
      const other = data.rows.find((row) => row !== name);
      return {...readFace(data), items: [], name: name.text, kicker: other?.label, known: other?.text};
    },
    write: (entry, content) => {
      const rows = [...(content.known ? [{id: "role", label: content.kicker || "Known for", text: content.known}] : []), {id: "name", label: "Name", text: content.name, big: true}];
      const events = [[{action: "focus", targets: []}, {action: "slate", targets: []}, {action: "write", targets: [rows[0].id]}],
                      [...rows.slice(1).map((row) => ({action: "write", targets: [row.id]})), {action: "clap", targets: []}]];
      return {data: {...writeFaceOrStart(entry, content), rows}, events};
    },
  },
  stage_bar: {
    read: (data) => ({...readFace(data), items: [], name: data.name, kicker: data.kicker, known: data.song}),
    write: (entry, content) => {
      const [{from, to}] = entry.example.data.shots;
      return {data: {...writeFaceOrStart(entry, content), kicker: content.kicker, song: content.known || NEW_WORDS, name: content.name, shots: [{src: content.src, from, to}]}, events: null};
    },
    settings: ["genre"],
  },
  poster_print: {
    read: (data) => ({...readFace(data), items: [], name: data.name, known: data.song}),
    write: (entry, content) => ({data: {...writeFaceOrStart(entry, content), song: content.known || NEW_WORDS, name: content.name}, events: null}),
    settings: ["genre"],
  },
  march_rise: {
    read: (data) => ({src: data.src, items: [], name: data.name, known: data.song}),
    write: (entry, content) => ({data: {src: content.src, song: content.known || NEW_WORDS, name: content.name}, events: null}),
  },
  sheet_secret: {
    read: (data) => ({src: data.src, items: [], name: data.name, known: data.title}),
    write: (entry, content) => ({data: {src: content.src, title: content.known || NEW_WORDS, name: content.name, secrets: [{...entry.example.data.secrets[0], text: NEW_WORDS}]}, events: null}),
  },
  cell_wall: {
    read: (data) => ({src: data.src, items: [], name: data.name, known: data.title}),
    write: (entry, content) => ({data: {src: content.src, name: content.name, title: content.known || NEW_WORDS, others: entry.example.data.others}, events: null}),
  },
  hall_doors: {
    read: (data) => ({src: data.src, items: [], name: data.name}),
    write: (entry, content) => ({data: {src: content.src, name: content.name}, events: null}),
  },
  recital_opening: {
    read: (data) => ({src: data.src, items: [], name: data.name}),
    write: (entry, content) => ({data: {src: content.src, name: content.name}, events: null}),
  },
};

const readMemorial = (data) => ({...data, items: []});
// a comic farewell brings no face box: the memorial starts with one the user moves onto the face
const writeMemorial = (entry, {items, photos, ...data}) => {
  const faceSchema = entry.dataSchema.properties.face;
  return {data: {...data, face: data.face ?? buildStartPlace(faceSchema, findPlaceKeys(faceSchema))}, events: null};
};
// the farewells of the comic, the jewel case, the pop-up book and the night train find the face by themselves, and their further photos stay with them
const writeFarewell = (entry, {items, face, photos, ...data}) => ({data, events: [[{action: "remember", targets: []}]]});
// the sand and the billboard have room for the name and the years alone
const writeSandFarewell = (entry, {place, ...content}) => writeFarewell(entry, content);

const withJob = (job, lookDict) => Object.fromEntries(Object.entries(lookDict).map(([name, look]) => [name, {job, settings: [], ...look}]));

// `events: null` keeps the example's own actions: they name nothing of the content.
export const PHOTO_LOOKS = {
  ...withJob("works", WORKS),
  ...withJob("life", LIFE),
  ...withJob("photo", PHOTO_PLACES),
  ...withJob("words", WORDS),
  ...withJob("who", WHO),
  ...withJob("memorial", {memorial_photo: {read: readMemorial, write: writeMemorial}, memorial_fade: {read: readMemorial, write: writeMemorial},
                          comic_farewell: {read: readMemorial, write: writeFarewell}, jewel_farewell: {read: readMemorial, write: writeFarewell},
                          popup_farewell: {read: readMemorial, write: writeFarewell}, train_farewell: {read: readMemorial, write: writeFarewell},
                          highway_farewell: {read: readMemorial, write: writeSandFarewell},
                          sea_farewell: {read: readMemorial, write: writeSandFarewell},
                          march_farewell: {read: ({signs, ...data}) => readMemorial(data), write: writeSandFarewell},
                          sheet_farewell: {read: ({song, ...data}) => readMemorial(data), write: writeSandFarewell},
                          cell_farewell: {read: readMemorial, write: writeSandFarewell},
                          hall_farewell: {read: readMemorial, write: writeSandFarewell},
                          recital_farewell: {read: readMemorial, write: writeSandFarewell}}),
};
