// The models of a music video with the licence of each, what it asks, and whether a model server has it, all in one place to read.
import {Text, Title} from "@mantine/core";
import {ModelLicence} from "./ModelLicence.jsx";

export function MusicModelsPart({cardList, problem}) {
  return (
    <section className="music-part" aria-label="The models and their licences">
      <Title order={2} size="h3">The models and their licences</Title>
      <Text>Read a model's licence before you use it. A model's output can be forbidden to publish in some places, and the licence says where.
        The licences here are the ones the program itself prints when a tool runs.</Text>
      {problem && <Text c="red" role="alert">{problem}</Text>}
      {!cardList && !problem && <Text c="dimmed">Reading the licences…</Text>}
      {cardList && (
        <ul className="music-file-list" aria-label="The models">
          {cardList.map((card) => <li key={card.id}><ModelLicence card={card} headingOrder={3} /></li>)}
        </ul>
      )}
    </section>
  );
}
