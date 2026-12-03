# Feedback register: large-language-model style

Every piece of the owner's feedback on a video in this style is one numbered item here, with the owner's words, the rule
it became (written in `agent-context/styles/large-language-model.md`) and how it is checked. Two gates read this file
before a video goes to the owner:

1. `scripts/audit_feedback.py <project.json>` checks every item marked **script** from the Studio project and prints PASS
   or FAIL for each item id. It exits 1 on any FAIL. Run it before every render.
2. A critic agent reads this whole file, the style and the rendered video (frames and voice) and checks every item marked
   **critic**, listing the items the video breaks, each with the scene and the second. Its findings are fixed before the
   video is sent.

A new piece of feedback is added here in the turn it is given: the item, the rule in the style, and the check (a script
check when the project shows it, else a critic check).

| Id | The owner's words (short) | The rule | Check |
|---|---|---|---|
| F01 | "Save every scene template as a ready-made." | A scene built or changed is saved as a ready-made before moving on. | critic |
| F02 | "Say some use cases: a company, a hospital, a university, a city office, and give an example (an employee needs a laptop)." | A scene before the process names the four places, each with who asks and who approves, then an example. | script |
| F03 | "The frontend expectation is not only the drag and drop." | The frontend is explained over several scenes, one expected part each. | script |
| F04 | "'To approve the approved' is not a good formulation." | Columns are named for what they hold ("Waiting for approval", "Approved", "Rejected"). | script |
| F05 | "Fade the music out gradually to a limit." | The music is the synthwave loop; its fade is slow and deep. | script (music), critic (fade) |
| F06 | "Use V3 sound." "Cyberpunk synthwave music." | Voice effect `neon-radio`, music `cyberpunk-synthwave-loop`, narrator Puck. | script |
| F07 | "I said full screen recording. It is the hundredth time." | Every recording scene is `layout: full`. | script |
| F08 | "Use the full name and the version when you introduce the model." "The last Haiku version." | The first spoken mention of the model is "Claude Haiku 5.5". | script |
| F09 | "Introduce HotRod as a fork of Strata." | The first scene says HotRod is a fork of Strata. | script |
| F10 | "There is nothing called branches, it is a requirement." | The word "branch" is never written or spoken. | script |
| F11 | "The characters are very shitty, choose some cyberpunk." | The use-case talk has `hacker` or `android` looks. | script |
| F12 | "We say nothing about other local models." | No sentence compares with or names other local models. | script |
| F13 | "We should zoom in, in a diagram and any recording: move the camera to each block, zoom out at the end, wait before the next scene." | Diagram scenes keep the camera on (camera zoom not 0); every walkthrough has a `zoom` action. | script |
| F14 | "The conversation doesn't make sense: one asking, one explaining." | Each line answers the line before. | critic |
| F15 | "We don't know if the characters or the narrator are talking; no moving mouths." | Lines of the talk are spoken by a woman or a man voice, the narrator only introduces; the speaker's mouth moves. | script (speakers), critic (mouths) |
| F16 | "You forgot to introduce the scene." | A scene's first animation is the narrator introducing it. | script |
| F17 | "The spoken word and the camera movement are not in sync." | Picture, bubble and camera land with the voice. | critic |
| F18 | "It's about use cases, not about showing the process is complex." | The use-case scenes talk about places and who asks and approves. | script |
| F19 | "The last scene is too primitive." | The last scene is the score screen. | script |
| F20 | "When you say 'fixes more of what it is told', explain what it means with an example." | The scene that first shows "faults fixed" explains it with an example, and so does the score screen. | script |
| F21 | "Make all the video currency in dollars." | No euro sign or word in spoken words or scene text. | script |
| F22 | "Estimate the cost only if we have the numbers." | No cost is spoken without numbers in the records. | critic |
| F23 | "A full walkthrough of the frontend of both models: open the UI, click in it, explain, show the errors." | Both models have the same walkthrough scenes. | script |
| F24 | "The background of the walkthrough is so contrast, make it white." "The model name covers the browser; put it in a bar." | Walkthrough pages are white with the title in a slim bar above the recording. | critic |
| F25 | "No teaser: the opening says what the video is." | Scene 1 is titled "Benchmarking" and names the models. | script |
| F26 | "I dislike dark looks and the gold accent." | Light look, accent `#0d664a`. | script (accent), critic (look) |
| F27 | "The sound is reading T I as die." | The card is spelled "T I" in the spoken words. | script |
| F28 | "It doesn't say the follow-up calls are only for repair." | The setup scene says the follow-up calls are only to repair. | script |
| F29 | "I don't need an avatar." | No scene has an avatar. | script |
| F30 | "Frontend and backend are one word." | No "front end" or "back end" in words or titles. | script |
| F31 | "Quality gate: the full render must not be refused." | The full render finishes with no scene refused by its checks. | script (run folder) |
| F32 | "Each walkthrough zooms onto what the narrator talks about." | Walkthrough animations that name a fault or a key part carry a `zoom` on a mark. | script |
| F33 | "Walkthrough video blocked by same overlay text. You learn nothing." | The title of a walkthrough sits in a bar at the top edge; the recording starts below the bar and nothing of it is under the title. | script (rendered frames: `scripts/audit_video_frames.py`), critic |
| F34 | (critic, round 1) The recording area is black for the first seconds of every walkthrough. | The walk's own black start is cut (clip start 1.5 s); no walkthrough frame is black. | script (frames) |
| F35 | "I dislike the gold accent." (found again in the full video: the full build ignored the project's accent) | The full build paints the project's accent (`styleColours.accent`) in every scene, not the look's gold. | script (frames: the line under the bar is the accent), critic |
| F36 | "The spoken word and the camera movement are not in sync." (critic, round 1: five walkthroughs ran 6 to 10 s ahead of the voice) | In a walkthrough the film shows what the voice says at that second; the play speed is set per scene to match. | critic |
| F37 | "It looked nice. Now create a draft in the long (wide) format, the same video, but short: not 18 minutes, about 3 or 4 minutes. Focus more on the result and the setup." | A short version of the video exists as its own project: 3 to 4 minutes, wide, with the setup and the results as the main parts. | script (length of the short project), critic |
| F38 | "You need to change the whole text, the whole speaking, to be more compacted. It's not about deleting, it's about summarizing, with focus on what matters." (about the short draft) | The short version's words are rewritten as a summary: every scene's words are shorter than the long version's, none is the same text. | script (word counts against the long project), critic |
| F39 | "Add a last scene: a quick compacted walkthrough that shows the design of the UI." (about the short draft) | The short version ends with one short walkthrough scene after the final score or before it, showing the app's design. | script (a screen recording scene in the short project), critic |
| F40 | "The scene about how the app is tested can be dropped." (short draft) | The short version has no scene about how the apps were made and tested. | script |
| F41 | "The two repair steps can be merged in one box: two follow-up calls maximum." (short draft) | The setup scene has one repair box saying at most two follow-up calls, only to repair. | script |
| F42 | "It is very important to speak the difference in design: the look and feel and the different points, at the start. For example: model X has a much nicer design, better styling; on the other hand a feature is broken. The user does not need to look at all UI details; only if they want to." (design walkthrough of the short draft) | A design scene opens with spoken words that compare the look and feel of both apps and name the main faults, before any walkthrough detail; only what the frames show is claimed. | script (the first animation names both models and the words `design` or `look`), critic |
| F43 | "In the design you talked about two models, but the scene showed only Haiku. The view should be synced: it should switch while you talk about the different models. This is a rule, but sometimes you keep forgetting it." | Whenever the words are about a model (or a thing), the picture shows that model's own recording or card at that moment; a scene never talks about two models over one model's picture. | script (a walkthrough scene's words name only its own model), critic |
| F44 | "This video looks nice. I want this as the default style. But you forgot to add the walkthrough at the end as optional, so the viewer can stay and look more at the UI." | The short version ends with a card that says the rest is optional, then the full walkthrough scenes of both models. | script (the short project ends with the walkthrough scenes of both models), critic |
| F45 | "You need to add time stamps, more description and more detail. The whole thing is a test of the best configuration for uploading; once ready we make it public. If you use resources that need to be mentioned, put them in the details, like music. Update the script or instruction for future videos: do not let me repeat myself." (YouTube upload) | Every upload has a description with chapters (time stamps from the render's own timing), the test in detail, the results, and credits for the music, voice, fonts and icons the video uses; the video is private until the owner says public. | script (`scripts/youtube_description.py` writes it) |

| F46 | "The hardware scene showed the disk fully used and RAM 24 GB. Find the model's real size on the internet and calculate how many GB sit on the card, in RAM and on the disk. The disk is an M.2 NVMe SSD. RAM is 16 GB, XMP profile on, 3600 MHz." | The hardware scene states the machine's real parts (card 16 GB, RAM 16 GB with XMP at 3600 MHz, M.2 NVMe SSD), the model's size looked up from its source, and fills card, then RAM, then the disk only with what is left; the disk is never shown full unless it is. | script (hardware scene has RAM 16 and no 24 or 78 GB), critic |
| F47 | "The results table: I don't like it, make a better design." | The results scene shows bars in panels (first build, faults fixed, working time) with one model's bars shown while its words are spoken, never a plain table. | script (the results scene is not `results_table`), critic |
| F48 | "Add a legal disclaimer to the description: we are not responsible, AI can make mistakes." | Every YouTube description ends with a disclaimer (as is, no warranty, AI can make mistakes, no liability). | script (`scripts/youtube_description.py` writes it) |
| F49 | "The NVMe is 1 TB. Show the right amount in the progress bar; you show it as if it were full. It already holds the system and other files: show that part in another colour, about 40 percent used, then the model on top." | A disk in the hardware scene is drawn at its real capacity (1 TB) as one bar: what the system and other programs already use in its own colour, the model's share in the accent colour, the rest empty. | script (the hardware scene's disk has a bar with its capacity and used share), critic |
| F50 | "The results scene is still not understandable. Try again." | The results scene is readable at one look: each model's own card with big numbers and plain words, not small bars with tiny units. | critic |
| F51 | "Always write the feedback and update the style; this is for the long term: another benchmark must give exactly the video we make now." | Every owner correction is written into the register and the style file in the same turn it arrives. | working rule |
| F52 | "Create a style examples folder: small pictures of the scenes, the resources used, as little size as possible, pushed to git. The whole video as the example makes no sense: a worker would have to read the video again." | The style has an examples folder with one small picture per kind of scene, its settings and the resources it uses; never the whole video. | critic |
| F53 | "'Fourteen right at first': what does that mean? Explain it in the words or the text: is it a requirement, a fix, functional or not?" | A number on a card or in the words always says what it counts: "13 of 14 requirements worked", and the scene says once what a requirement is (one thing the app must do, checked in a browser) and what a fault is (one thing the check found not working; a requirement can hold several). | critic |
| F54 | "Mention the detail of each repair: the first repair fixed 5 issues and created 2 new ones; then the second. Very important feedback and instruction. If a model's repair created no new issues, we do not say 'zero': we omit it." | The results scene gives, for each repair round, how many faults were sent, how many were fixed and (only when there are some) how many new faults came up; a round with no new faults says nothing about new faults. | critic |
| F55 | "I want the title of the video to have HotRod in it, and the search words: HotRod, fork of Strata." | The YouTube title names HotRod (a fork of Strata) and the video's search words include HotRod, Strata and the models; both come from `scripts/youtube_description.py`. | script |
| F56 | (the PC's measurement) "Why HotRod reads long prompts faster: every request pays a fixed start cost of about 3.7 seconds; this can be interesting in the speed scene, compacted." | The speed scene says why reading is faster on longer prompts: a fixed start cost of about 3.7 seconds per request that a short prompt feels and a long one hardly notices; the speed levels off near 1,000 tokens a second. | critic |
| F57 | "You did not explain the fault. After the repair the worker fixed, but at the same time created new issues; explain that." | The results scene explains, before the numbers, that a repair can fix faults and at the same time cause new ones, which go to the next repair. | critic |
| F58 | "Mention the fault that was meant to be repaired and the issue that the repair created." | For each model the results scene names one real fault a repair was meant to fix and one real new issue a repair caused (from the review notes of each round), not only counts. | critic |
