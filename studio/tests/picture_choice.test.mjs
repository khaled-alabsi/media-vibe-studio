// The rules of a photo box and a recording box of the form (`picture_choice.js`), and the contracts that use them.
// Run: node --test studio/tests/picture_choice.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync, readdirSync} from "node:fs";
import * as choice from "../web/src/picture_choice.js";
import * as rules from "../web/src/schema_rules.js";

const PHOTO_BOX = {type: "string", prefix_choices: [{value: "resource:", title: "A picture you gave"}]};
const MIXED_BOX = {type: "string", prefix_choices: [{value: "object:", title: "A picture from the library"}, {value: "photo:", title: "A photo of a real thing"},
                                                    {value: "resource:", title: "A picture you gave"}]};
const RECORDING_BOX = {type: "string", media: "recording", prefix_choices: [{value: "resource:", title: "A recording you added"}, {value: "sample:", title: "The sample recording"}]};
const FILE_LIST = [{file: "picture-1.jpg", prompt: "Rome 1985.jpg"}, {file: "recording-1.mp4", prompt: "walk.mp4"}];
const TEMPLATES_DIR = new URL("../../renderer_web/templates/", import.meta.url);

test("a box offers the files it can hold: photos, recordings, or both for a clip or photo", () => {
  const names = (schema) => choice.listBoxFiles(schema, FILE_LIST).map((picture) => picture.prompt);
  assert.deepEqual(names(PHOTO_BOX), ["Rome 1985.jpg"]);
  assert.deepEqual(names(RECORDING_BOX), ["walk.mp4"]);
  assert.deepEqual(names({...RECORDING_BOX, takes_pictures: true}), ["Rome 1985.jpg", "walk.mp4"]);
  assert.equal(choice.listBoxFileTypes(PHOTO_BOX), "image/png,image/jpeg");
  assert.equal(choice.listBoxFileTypes(RECORDING_BOX), "video/mp4");
  assert.equal(choice.listBoxFileTypes({...RECORDING_BOX, takes_pictures: true}), "video/mp4,image/png,image/jpeg");
});

test("a file is called by the name it had, the example's file by what it is", () => {
  assert.equal(choice.sayPictureName(PHOTO_BOX, "resource:picture-1.jpg", FILE_LIST), "Rome 1985.jpg");
  assert.equal(choice.sayPictureName(PHOTO_BOX, "resource:gone.jpg", FILE_LIST), "gone.jpg (not in this project)");
  assert.equal(choice.sayPictureName(PHOTO_BOX, "sample:example-photo.jpg", FILE_LIST), "The example's picture");
  assert.equal(choice.sayPictureName(RECORDING_BOX, "sample:screen-recording.mp4", FILE_LIST), "The example's recording");
  assert.equal(choice.sayPictureName(MIXED_BOX, "object:tractor", FILE_LIST), "tractor");
  assert.equal(choice.sayPictureName(PHOTO_BOX, "", FILE_LIST), "");
});

test("the small picture has an address for a file of the project and for the example's, and none for words", () => {
  assert.equal(choice.findPictureAddress("resource:picture-1.jpg", "my-film"), "api/projects/my-film/media/picture-1.jpg");
  assert.equal(choice.findPictureAddress("sample:example-photo.jpg", "my-film"), "media-vibe-studio/assets/samples/example-photo.jpg");
  assert.equal(choice.findPictureAddress("object:tractor", "my-film"), "");
  assert.equal(choice.findPictureAddress("", "my-film"), "");
});

test("the example's picture is in the kind of the project's files, so no menu springs back to it defect", () => {
  // Defect: with the example's picture in the box, choosing "A picture you gave" changed nothing and the menu showed the example again.
  // Fix: the example and the project's files are one kind, chosen with small pictures, and a kind with words keeps the value until it is typed.
  assert.equal(choice.readPictureKind(PHOTO_BOX, "sample:example-photo.jpg"), "project");
  assert.equal(choice.readPictureKind(PHOTO_BOX, ""), "project");
  assert.equal(choice.readPictureKind(MIXED_BOX, "photo:old bridge"), "photo:");
  assert.equal(choice.readPictureKind(PHOTO_BOX, "https://a.b/c.jpg"), "typed");
  assert.deepEqual(choice.listWordKinds(PHOTO_BOX), [], "a box of photos alone has no menu of kinds");
  assert.deepEqual(choice.listWordKinds(MIXED_BOX).map((kind) => kind.value), ["object:", "photo:"]);
});

test("the words go along from one word kind to the other, and a file's name never turns into words", () => {
  assert.equal(choice.changePictureKind(MIXED_BOX, "object:tractor", "photo:"), "photo:tractor");
  assert.equal(choice.changePictureKind(MIXED_BOX, "object:tractor", "project"), undefined, "the tractor stays until a file is chosen");
  assert.equal(choice.changePictureKind(MIXED_BOX, "resource:picture-1.jpg", "photo:"), undefined, "the file stays until words are typed");
  assert.equal(choice.changePictureKind(MIXED_BOX, "", "photo:"), undefined);
});

test("the same file added twice stands in the project and in the scene once defect", () => {
  // Defect: a photo uploaded five times stood five times in the list. Fix: the server gives the kept file back, and each list holds it once.
  const project = {pictures: FILE_LIST, scenes: [{id: "one", pictures: ["picture-1.jpg"]}, {id: "two"}]};
  assert.deepEqual(choice.joinKeptFiles(project, "one", [{file: "picture-1.jpg", prompt: "Rome 1985.jpg", url: "x"}]), project);
  const more = choice.joinKeptFiles(project, "two", [{file: "picture-2.jpg", prompt: "Oslo.jpg", credit: "me", url: "x"}]);
  assert.deepEqual(more.pictures.at(-1), {file: "picture-2.jpg", prompt: "Oslo.jpg", credit: "me"});
  assert.deepEqual(more.scenes[1].pictures, ["picture-2.jpg"]);
  assert.equal(more.scenes[0], project.scenes[0], "the other scene is left alone");
});

test("a photo put where a clip was makes the item a photo, and what only a clip has goes defect", () => {
  // Defect: footage_mix kept "clip" with a photo in the box, and a photo with the clip's start second, and refused the scene.
  // Fix: the chosen file sets the kind, and a box of the other kind goes with it.
  const contract = JSON.parse(readFileSync(new URL("footage_mix.contract.json", TEMPLATES_DIR), "utf8"));
  const schema = contract.data_schema.properties.footage.items;
  const clip = {id: "first", kind: "clip", src: "resource:picture-1.jpg", clip_start: 2, speed: 2};
  const photo = rules.followShownBoxes(schema, choice.followFileKind(schema, clip, "src"), "kind", () => "never asked");
  assert.deepEqual(photo, {id: "first", kind: "photo", src: "resource:picture-1.jpg"});
  const back = {...photo, src: "sample:footage-clip.mp4", move: "across"};
  assert.deepEqual(rules.followShownBoxes(schema, choice.followFileKind(schema, back, "src"), "kind", () => "never asked"),
                   {id: "first", kind: "clip", src: "sample:footage-clip.mp4"});
  assert.equal(choice.followFileKind(schema, {...photo, src: ""}, "src").kind, "photo", "an empty box says nothing about the kind");
  assert.equal(choice.followFileKind(schema, clip, "id"), clip);
});

test("no tool asks a person to type resource: and a file's name defect", () => {
  // Defect: film_archive, film_cans, lobby_wall and video_shelf took a photo as text to type. Fix: each photo box names its kinds, so the form
  // draws the photo box with its small picture and Upload.
  const typedList = [];
  const walk = (node, template) => {
    if (Array.isArray(node)) {
      node.forEach((child) => walk(child, template));
    } else if (node && typeof node === "object") {
      if (node.type === "string" && /resource:/.test(node.hint || "")) {
        typedList.push(`${template}: ${node.title}`);
      }
      Object.values(node).forEach((child) => walk(child, template));
    }
  };
  for (const name of readdirSync(TEMPLATES_DIR).filter((file) => file.endsWith(".contract.json"))) {
    walk(JSON.parse(readFileSync(new URL(name, TEMPLATES_DIR), "utf8")).data_schema, name.split(".")[0]);
  }
  assert.deepEqual(typedList, []);
});
