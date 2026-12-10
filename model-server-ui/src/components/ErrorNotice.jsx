// The one place an error from the server is shown: a red notice under the form, in plain words. Nothing shows when all works.
import {Alert, Button, Stack, Text} from "@mantine/core";
import {IconAlertTriangle} from "@tabler/icons-react";
import {describeError, SETUP_COMMAND} from "../api/error_words.js";
import {useModels} from "../models_context.jsx";
import {CopyCommand} from "./CopyCommand.jsx";

// `error` is a ModelServerError (or null); `toolName`, `modelName` and `clip` shape the words (see describeError).
export function ErrorNotice({error, toolName, modelName, clip}) {
  const {serverUrl, reload} = useModels();
  if (!error) {
    return null;
  }
  const words = describeError(error, {toolName, modelName, serverUrl, clip});
  return (
    <Alert color="red" variant="light" icon={<IconAlertTriangle size={18} />} role="alert" className="error-notice">
      <Stack gap="xs">
        <Text size="sm">{words.message}</Text>
        {words.needsSetup && (
          <>
            <Text size="sm">Run this on the machine that runs the model server:</Text>
            <CopyCommand command={SETUP_COMMAND} />
          </>
        )}
        {words.reloadModels && <Button size="xs" variant="default" onClick={reload}>Reload the list of models</Button>}
      </Stack>
    </Alert>
  );
}
