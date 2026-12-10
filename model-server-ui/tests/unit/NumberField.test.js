import {describe, expect, it} from "vitest";
import {stepValue} from "../../src/components/NumberField.jsx";

describe("the − and + of a number field on a touch screen", () => {
  it("moves one step and rounds away the float error (1 + 0.1 is 1.1, not 1.1000000000000001)", () => {
    expect(stepValue({value: 1, step: 0.1, min: 0.5, max: 2, decimalScale: 2, direction: 1})).toBe(1.1);
    expect(stepValue({value: 1, step: 0.1, min: 0.5, max: 2, decimalScale: 2, direction: -1})).toBe(0.9);
  });

  it("stays between min and max", () => {
    expect(stepValue({value: 2, step: 0.1, min: 0.5, max: 2, decimalScale: 2, direction: 1})).toBe(2);
    expect(stepValue({value: 1, step: 1, min: 1, max: 30, direction: -1})).toBe(1);
  });

  it("fills an empty field with min, or 0 when there is none", () => {
    expect(stepValue({value: "", step: 1, min: 1, direction: 1})).toBe(1);
    expect(stepValue({value: "", step: 0.1, decimalScale: 2, direction: 1})).toBe(0);
  });
});
