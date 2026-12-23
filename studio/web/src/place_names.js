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

// The same for the place a dive falls on, and the city shown on the way.
export function followDive(before, scene) {
  const data = followName(before.data, scene.data, "name");
  return {...scene, data: data.city ? {...data, city: followName(before.data?.city, data.city, "name")} : data};
}
