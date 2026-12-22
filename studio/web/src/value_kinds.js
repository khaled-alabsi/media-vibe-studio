// The kinds a field that may hold one of several values (an `anyOf`, a `oneOf`, a list of types) offers by name, and
// what the value held becomes when another kind is chosen.

// What a value of one kind is called: the title the contract gives the kind, else a word for its JSON type.
export function nameKind(schema) {
  if (schema.title) {
    return schema.title.charAt(0).toLowerCase() + schema.title.slice(1);
  }
  if (schema.type === "string") {
    return "a name";
  }
  if (schema.type === "number" || schema.type === "integer") {
    return "a number";
  }
  if (schema.type === "boolean") {
    return "on or off";
  }
  if (schema.type === "array") {
    return (schema.items || {}).type === "number" ? "coordinates" : "a list";
  }
  return "settings";
}

// What each kind of a field with a list of types is called: the field's own title names the field, never one of its kinds, and a field
// that names other things of the content holds one of them or several.
export function nameTypeKind(schema) {
  if (typeof (schema.type === "array" ? schema.items?.choose_from : schema.choose_from) === "string") {
    return schema.type === "array" ? "several of them" : "one of them";
  }
  return nameKind({...schema, title: undefined});
}

// A number moved into the kind chosen: into both places of a smallest and biggest value, and out of one as its biggest.
// undefined when there is nothing to carry, so the chosen kind starts empty.
export function carryNumbers(value, schema) {
  const isNumber = (item) => typeof item === "number";
  if (schema.type === "number" && Array.isArray(value) && value.length > 0 && value.every(isNumber)) {
    return value[value.length - 1];
  }
  if (isNumber(value) && Array.isArray(schema.prefixItems) && schema.prefixItems.every((place) => place.type === "number")) {
    return schema.prefixItems.map(() => value);
  }
  return undefined;
}
