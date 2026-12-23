// The places of the earth by their names: 7,577 cities, islands and capes from Natural Earth (assets/geo/place-names.json), the largest city first.
// A box whose contract says `finds_place` offers them, and a name typed anywhere, on the picture too, moves its pin there.

let placeList = [];                 // {name, country, lat, lon, nameList, keyList}: every name of the place, and the same names folded
let placeByKey = new Map();         // folded name -> the largest place of that name

// "Zürich" and "zurich" are one name: small letters, no accents.
const foldName = (name) => String(name ?? "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();

// Keep the list the server gave: rows of [name, country, latitude, longitude, its other names ...].
export function keepPlaces(rowList) {
  placeList = rowList.map(([name, country, lat, lon, ...otherList]) => {
    const nameList = [name, ...otherList];
    return {name, country, lat, lon, nameList, keyList: nameList.map(foldName)};
  });
  placeByKey = new Map();
  // a place's own name comes before another's name in some language: "Mexico" as a word for the city never hides a town called so
  for (const pickKeys of [(place) => place.keyList.slice(0, 1), (place) => place.keyList.slice(1)]) {
    for (const place of placeList) {
      for (const key of pickKeys(place)) {
        if (!placeByKey.has(key)) {
          placeByKey.set(key, place);
        }
      }
    }
  }
}

export const hasPlaces = () => placeList.length > 0;

// Give me the place of exactly this name, or null.
export function findPlaceByName(name) {
  const key = foldName(name);
  return key === "" ? null : placeByKey.get(key) ?? null;
}

// Give me up to `most` places whose name starts with the text, in any language, the largest first; `typedName` is the name of the place that
// was typed ("Copenhagen", never "København" for it).
export function findPlaces(text, most) {
  const start = foldName(text);
  const foundList = [];
  for (const place of start === "" ? [] : placeList) {
    const at = place.keyList.findIndex((key) => key.startsWith(start));
    if (at >= 0) {
      foundList.push({...place, typedName: place.nameList[at]});
    }
    if (foundList.length === most) {
      break;
    }
  }
  return foundList;
}

// Give me the record with its point on `place`, and its country where the record holds one.
export const putPlace = (record, place) => ({...record, lat: place.lat, lon: place.lon, ...(record.country === undefined ? {} : {country: place.country})});

// Give me the record at the place its new name says, when the name is known and the point was not changed with it.
function followName(before, record, nameKey) {
  const isRenamed = before && record && before[nameKey] !== record[nameKey] && before.lat === record.lat && before.lon === record.lon && before.country === record.country;
  const place = isRenamed ? findPlaceByName(record[nameKey]) : null;
  return place ? putPlace(record, place) : record;
}

// Give me the changed scene with the pins of a globe or a map at the places their new names say.
export function followPins(before, scene) {
  const beforeById = new Map((before.data?.places || []).map((place) => [place.id, place]));
  return Array.isArray(scene.data.places) ? {...scene, data: {...scene.data, places: scene.data.places.map((place) => followName(beforeById.get(place.id), place, "label"))}} : scene;
}

// ---- the fall from space ----

export const EXAMPLE_PLACE = "Santorini";       // the place of the dive's own sample pictures
export const isExamplePicture = (picture) => String(picture?.src).startsWith("sample:example-space");
export const hasExamplePictures = (data) => (data?.pictures || []).some(isExamplePicture);

const hasStep = (scene, action) => scene.animations.some((animation) => (animation.events || []).some((event) => event.action === action));

// Give me the scene without the steps `isGone` names; an animation that held only them, and no words, goes with them.
function dropSteps(scene, isGone) {
  const isLeft = (animation) => (animation.events || []).some((event) => !isGone(event)) || String(animation.words || "").trim() !== "";
  const animations = scene.animations.filter((animation) => !(animation.events || []).some(isGone) || isLeft(animation))
    .map((animation) => ((animation.events || []).some(isGone) ? {...animation, events: animation.events.filter((event) => !isGone(event))} : animation));
  return {...scene, animations: animations.length > 0 ? animations : [{...scene.animations[0], events: []}]};
}

// Give me the scene with a step of its own for a part of the content that came (`isNow`), or without the step of a part that went. `place` is the
// animation it is put before.
function followPart(before, scene, action, isHeld, place) {
  const [wasHeld, isNow] = [isHeld(before.data), isHeld(scene.data)];
  if (wasHeld && !isNow) {
    // the step itself may be gone already, since its part is (`needs_data`): the animation that held only it is looked for in the scene before
    const isSameCount = before.animations.length === scene.animations.length;
    const isEmptied = (animation, at) => isSameCount && (animation.events || []).length === 0 && (before.animations[at].events || []).some((event) => event.action === action);
    const restored = {...scene, animations: scene.animations.map((animation, at) => (isEmptied(animation, at) ? {...animation, events: [{action, targets: []}]} : animation))};
    return dropSteps(restored, (event) => event.action === action);
  }
  if (wasHeld || !isNow || hasStep(scene, action) || hasStep(scene, "rise")) {
    return scene;
  }
  const added = {words: "", mood: scene.animations[place - 1]?.mood ?? "calm", events: [{action, targets: []}]};
  return {...scene, animations: [...scene.animations.slice(0, place), added, ...scene.animations.slice(place)]};
}

const hasPhoto = (data) => String(data?.photo?.src ?? "") !== "";
const hasCity = (data) => String(data?.city?.name ?? "") !== "" && Number.isFinite(data.city.lat) && Number.isFinite(data.city.lon);

// The same for the place a dive falls on, and the city shown on the way. The example's pictures show the example's place, so they go with their
// zooms when the place moves; the photo at the end and the city come with their own step.
export function followDive(before, scene) {
  let data = followName(before.data, scene.data, "name");
  data = data.city ? {...data, city: followName(before.data?.city, data.city, "name")} : data;
  let followed = {...scene, data};
  const isMoved = before.data?.lat !== data.lat || before.data?.lon !== data.lon;
  if (isMoved && hasExamplePictures(data)) {
    const goneSet = new Set(data.pictures.filter(isExamplePicture).map((picture) => picture.id));
    followed = dropSteps({...followed, data: {...data, pictures: data.pictures.filter((picture) => !isExamplePicture(picture))}},
                         (event) => event.action === "zoom" && goneSet.has(event.targets?.[0]));
  }
  const countryPlace = followed.animations.findIndex((animation) => (animation.events || []).some((event) => event.action === "country"));
  followed = followPart(before, followed, "city", hasCity, countryPlace + 1);
  return followPart(before, followed, "photo", hasPhoto, followed.animations.length);
}

// Give me the words for the pictures a dive lost with its move to another place, or "".
export const sayDiveChange = (before, scene) => (hasExamplePictures(before.data) && !hasExamplePictures(scene.data) && before.data.name !== scene.data?.name
  ? `The example's pictures of ${EXAMPLE_PLACE} are gone: add your own under “Pictures from space”` : "");
