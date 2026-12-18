// A model's licence in words, with what the licence asks and whether a model server has the model: what the user reads before the
// model is used. Its conditions come from the program's record of the model, so the page shows what the program itself prints.
import {Text, Title} from "@mantine/core";
import {makeSentence, sayDuration} from "./music_video_model.js";

// `card` is one entry of the models list; `heading` is the level of its title (a part of its own is 3, one inside a tab 4).
export function ModelLicence({card, headingOrder = 4}) {
  return (
    <div className="model-licence" data-model={card.id}>
      <Title order={headingOrder} size="h5">{card.fullName}</Title>
      <Text size="sm">{card.role} Made by {card.maker}. Its licence is {card.licence}.</Text>
      {card.conditions && <Text size="sm" className="model-conditions"><strong>What the licence asks:</strong> {makeSentence(card.conditions)}</Text>}
      <Text size="sm">{card.serverNote}</Text>
      {card.secondsPerItem && <Text size="sm" c="dimmed">The model's own record says one run of it takes about {sayDuration(card.secondsPerItem)}.</Text>}
      {card.huggingFaceUrl && <Text size="sm"><a href={card.huggingFaceUrl} target="_blank" rel="noreferrer">Read the model's own page</a></Text>}
    </div>
  );
}
