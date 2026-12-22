// A fault in one part of the page (the picture, the details, the scene list) stops that part alone: the rest stays, and the part
// says so with a button that draws it again. It draws itself again after the next change too, so Undo brings it back.
import React from "react";
import {Button, Stack, Text} from "@mantine/core";

export class PartBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = {hasFailed: false, change: props.change};
  }

  static getDerivedStateFromError() {
    return {hasFailed: true};
  }

  // `change` is what the part draws: a new value after a fault is a new try
  static getDerivedStateFromProps(props, state) {
    return props.change === state.change ? null : {hasFailed: false, change: props.change};
  }

  render() {
    if (!this.state.hasFailed) {
      return this.props.children;
    }
    return (
      <Stack className="part-stopped" role="alert" align="flex-start" gap="sm" p="md">
        <Text>{this.props.name} stopped because of a fault. Undo the last change, or load this part again.</Text>
        <Button variant="default" onClick={() => this.setState({hasFailed: false})}>Reload this part</Button>
      </Stack>
    );
  }
}
