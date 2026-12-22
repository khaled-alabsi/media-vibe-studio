// A new arrow between two boxes. Out of a decision (a diamond) the first one says yes and the second no, in the colours
// the flowchart's example gives its two ways out; every other arrow is bare.
const BRANCHES = [{label: "yes", colour: "success"}, {label: "no", colour: "danger", dashed: true}];

// The texts the schema's record cannot be without, each "New", in the records it cannot be without too (a message's request).
function fillNeededTexts(schema, leftOutList = []) {
  return Object.fromEntries((schema?.required || []).filter((key) => !leftOutList.includes(key)).flatMap((key) => {
    const field = schema.properties?.[key];
    return field?.type === "string" ? [[key, "New"]] : field?.type === "object" ? [[key, fillNeededTexts(field)]] : [];
  }));
}

// Does a link of this schema carry a name of its own? Then two things can be joined more than once: a client asks a server twice.
export function isNamedLink(linkSchema) {
  return Boolean(linkSchema?.required?.includes("id"));
}

// `linkSchema` is the schema of one link: a text it cannot be without (what causes a state's move) starts as "New", to be typed over,
// and its own name, where it has one, is made of the two it joins ("app-api", "app-api-2").
export function makeLink(links, source, targetId, linkSchema) {
  const link = {from: source.id, to: targetId, ...fillNeededTexts(linkSchema, ["id", "from", "to"])};
  if (isNamedLink(linkSchema)) {
    const usedSet = new Set(links.map((one) => one.id));
    const plainName = `${source.id}-${targetId}`;
    let name = plainName;
    for (let number = 2; usedSet.has(name); number += 1) {
      name = `${plainName}-${number}`;
    }
    link.id = name;
  }
  if (source.shape !== "decision") {
    return link;
  }
  const said = new Set(links.filter((one) => one.from === source.id).map((one) => one.label));
  const branch = BRANCHES.find((one) => !said.has(one.label));
  return branch ? {...link, ...branch} : link;
}
