// The frame every tool sits in: a form column (title, the endpoint it calls, the fields, a Run button) and the stage where the
// result shows. On a wide screen they stand side by side and each scrolls by itself; on a tablet and a phone the stage comes
// under the form, and on a phone the Run button stays above the bottom bar.
import {Button, Text, Title} from "@mantine/core";
import {useEffect, useRef} from "react";
import {IconPlayerStop, IconSparkles} from "@tabler/icons-react";
import {formatSeconds} from "../model_kinds.js";
import {useElapsedSeconds} from "../use_request.js";

// Stop and Run are two buttons with their own keys: when Stop ends the request, React must not turn the same button element into
// a submit button while the click that stopped it is still being handled, or that click would start the request again.
// `runIcon` replaces the sparkles of a run that makes something (a reload, a save). With no `onStop` the request cannot be
// stopped, so while it runs the bar shows its own button greyed and turning, never a Stop that does nothing.
export function RunBar({isRunning, canRun, onStop, runLabel = "Run", runIcon, startedAt, runningText = "Working", note}) {
  const seconds = useElapsedSeconds(startedAt);
  const icon = runIcon ?? <IconSparkles size={18} />;
  return (
    <div className="run-bar">
      {isRunning && onStop ? (
        <Button key="stop" type="button" variant="default" leftSection={<IconPlayerStop size={18} />} onClick={onStop}>Stop</Button>
      ) : (
        <Button key="run" type="submit" disabled={!canRun || isRunning} loading={isRunning} leftSection={icon}>{runLabel}</Button>
      )}
      <Text size="sm" className="run-note" role="status" aria-live="polite">
        {isRunning ? `${runningText}, ${formatSeconds(seconds)} so far` : note}
      </Text>
    </div>
  );
}

// The title's id carries the tool's id: every tool screen stays mounted, so one shared id would name every screen after the first.
export function ToolFrame({tool, onRun, runBar, stage, children}) {
  const titleId = `tool-title-${tool.id}`;
  return (
    <section className="tool" aria-labelledby={titleId}>
      <form className="tool-form" onSubmit={(event) => { event.preventDefault(); onRun?.(); }} noValidate>
        <div className="tool-form-scroll">
          <header className="tool-head">
            <Title order={1} id={titleId}>{tool.title}</Title>
            <Text className="endpoint-line" ff="monospace" size="xs">{tool.endpoint}</Text>
            <Text size="sm" mt={6}>{tool.summary}</Text>
          </header>
          <div className="tool-fields">{children}</div>
        </div>
        {runBar}
      </form>
      <div className="tool-stage" role="region" aria-label="Result">{stage}</div>
    </section>
  );
}

// The fields of a tool under its model dropdown. When `block` names a reason the tool cannot be used (see findToolBlock: no model
// installed, or the server does not answer) every field in it is off.
export function ToolFieldset({block, children}) {
  return <fieldset className="tool-fieldset" disabled={Boolean(block)}>{children}</fieldset>;
}

// A plate on the stage: a header row with a title, a line of facts in mono, and actions; then the body. When it appears below the
// form (a tablet or a phone) the page scrolls to it, so a person who tapped Run sees the result without looking for it.
export function StagePlate({title, facts, actions, children}) {
  const plateRef = useRef(null);
  useEffect(() => {
    plateRef.current?.scrollIntoView?.({block: "nearest"});
  }, []);
  return (
    <div className="stage-plate" ref={plateRef}>
      <div className="stage-plate-head">
        <div className="stage-plate-title">
          <Text fw={600} size="sm" component="h2">{title}</Text>
          {facts && <Text size="xs" ff="monospace" c="dimmed">{facts}</Text>}
        </div>
        {actions && <div className="stage-plate-actions">{actions}</div>}
      </div>
      <div className="stage-plate-body">{children}</div>
    </div>
  );
}

export function EmptyStage({children = "The result shows here."}) {
  return <Text className="empty-stage" size="sm" c="dimmed">{children}</Text>;
}
