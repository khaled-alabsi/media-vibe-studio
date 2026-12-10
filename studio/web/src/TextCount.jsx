import React from "react";
import {Text} from "@mantine/core";

import {readTextCount} from "./text_count.js";

export function TextCount({length, maxLength}) {
  const count = readTextCount(length, maxLength);
  return count && <Text span size="xs" c={count.colour} fw={count.isMarked ? 700 : 400}>{count.text}</Text>;
}
