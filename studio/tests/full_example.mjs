// A newly chosen tool starts with only the actions that show its content. A test of the other actions asks for the tool's
// whole example instead.

export const withFullExample = (entry) => ({...entry, example: {...entry.example, starts_with: undefined}});
