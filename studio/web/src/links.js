// A new arrow between two boxes. Out of a decision (a diamond) the first one says yes and the second no, in the colours
// the flowchart's example gives its two ways out; every other arrow is bare.
const BRANCHES = [{label: "yes", colour: "success"}, {label: "no", colour: "danger", dashed: true}];

export function makeLink(links, source, targetId) {
  const link = {from: source.id, to: targetId};
  if (source.shape !== "decision") {
    return link;
  }
  const said = new Set(links.filter((one) => one.from === source.id).map((one) => one.label));
  const branch = BRANCHES.find((one) => !said.has(one.label));
  return branch ? {...link, ...branch} : link;
}
