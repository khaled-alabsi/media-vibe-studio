# Let an AI agent drive the studio in your browser (WebMCP)

The studio page offers a set of tools to an AI agent that runs in your own browser, so the agent can build a video in the
studio you have open, wherever the studio is hosted (for example `https://example.com/studio/`). Nothing is exported
or imported: the agent changes the project you see, you watch each change appear, and the Undo button takes a change back.

## What the agent can do

- list your projects, open one, make a new one, close it;
- read the project, a scene, a tool's contract and the choices the studio offers (moods, languages, looks, faces);
- add, copy, move, delete and rename scenes, change a scene's tool and fill its content;
- write each animation's words, mood and actions; set a scene's avatar; set the project's name, language, face and look;
- check a scene and list what still looks unfinished;
- start the Fast preview and the Full video, read their progress, stop the Full video, show a finished video on the stage;
- export the project for the media-vibe-studio skill;
- give the agent its own guide (`studio/docs/agent-guide.md`), through the tool `get_studio_guide`.

## What it cannot do

The agent works as you, through your login: it opens only the projects you can open, and it calls the same server routes
the page calls. The server has no extra permission for it. It has no tool to delete a project or a video, to share a
project, or to log in.

## How to connect an agent

WebMCP is a proposal of the W3C Web Machine Learning group (`document.modelContext`, earlier drafts `navigator.modelContext`).
A page registers tools, and an agent that the browser knows reads them. The studio registers its tools when its page loads,
after you are logged in.

1. **A browser with WebMCP of its own.** Chrome 146 and later has it behind the flag `chrome://flags/#enable-webmcp-testing`
   ("WebMCP for testing"). Switch it on and restart the browser. The studio then uses it as it is.
2. **Any other browser.** The studio loads the MCP-B polyfill (the package `@mcp-b/global`, built into the page) when the browser
   has no WebMCP. It makes the same tools visible to a browser extension that talks to it. Install an extension that reads
   WebMCP tools and gives them to an agent, such as the *MCP-B Extension* in the Chrome Web Store (it has a chat and can
   relay the tools to local agents), then open the studio in a tab and ask its agent to build the video. The polyfill answers
   only a page of the studio's own address, so another site cannot reach your tools.
3. **Look at the tools first.** The *WebMCP - Model Context Tool Inspector* extension (Chrome Web Store) lists the tools a page
   offers and lets you call one by hand: a good first check that the studio's tools are there (34 tools, `get_status`
   among them).

Say to the agent: "Read the studio guide with get_studio_guide, then make a Short video about ... with 5 scenes."

## If no tools appear

- The page must be open on a project or the project list, and you must be logged in: before the login, the tools answer that
  nobody is logged in.
- Reload the page after you install the extension or switch on the flag.
- The browser console shows one line, "The studio's tools for an AI agent (WebMCP) are not available", when the tools could not be
  registered, with the reason.
