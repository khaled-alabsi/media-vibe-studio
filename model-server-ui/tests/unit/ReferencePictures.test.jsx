import {describe, expect, it} from "vitest";
import {addPictures} from "../../src/components/ReferencePictures.jsx";

describe("adding reference pictures", () => {
  it("keeps the pictures in the order given and never more than the most", () => {
    const one = new File(["1"], "1.png");
    const two = new File(["2"], "2.png");
    const three = new File(["3"], "3.png");
    expect(addPictures([one], [two], 4)).toEqual([one, two]);
    expect(addPictures([one, two], [three, one, two], 4)).toEqual([one, two, three, one]);
  });
});
