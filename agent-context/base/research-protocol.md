# Research protocol: how you research and how you write search queries

Read this to its last line before the first search of any research: about a person, a place, a thing or an event, at
the start of a video or later, when a step finds a fact or a picture missing. It says how a research is done and how
you search. It never says where the results go or what files a step writes: the step's own instruction says that. The
owner: "The research protocol is different from the research step instruction because it explains how research is
done generally and not for specific output format or output place. It's just how you do research, how you query."

## What a search is

A search is one query sent to one site's search. You read the results past the first page, open the promising pages,
and read each one whole. A result's snippet, a search engine's summary or an answer box is no source: open the page and
take the fact from its own words. If you take a fact from a snippet or a summary, its mistake becomes a fact of your
research.

One query that finds nothing proves only that this wording found nothing on this site. A subject is searched when you
have sent several queries in several formats to each site that holds its kind of information, and the last queries
brought nothing new.

A query that finds many results is read to its end, every page of it. Count what the site found and what you checked:
"170 found, 50 checked" is a search left a third done, and the free photos in the other 120 are lost. When a site's
page shows 20 results at a time, ask its API for more at once (Wikimedia Commons `srlimit=500`, then `sroffset` for the
next page; Openverse `page_size=50` and `page=2`, `3`, ...).

## Work in this order

1. **Who or what it is, and its timeline.** Read the encyclopedias and the official pages for the dates, the places and
   the events in order.
2. **The stories behind the events.** Read long interviews, memoirs and newspaper features for how each event began,
   who was there, what happened and what came of it, and what the subject said about it.
3. **Quotations.** Look for the subject's own words first, then the words of others about them, each with where and
   when it was said.
4. **Media.** Search every free archive below for photos, film clips, recorded interviews and sound, for each event.
   Collect every free photo of the subject you find, from every decade and every occasion of the life, never a handful:
   the steps after the research choose among them, and they cannot choose a photo nobody downloaded.
5. **Follow-up searches.** Each name, place, work or year a page mentions that you do not know yet is a new query. An
   event that still lacks how it began, what happened or what came of it gets its own queries.

If you search for media first, you collect pictures of events the story never tells, and miss the events it does tell.

## Which site gives which kind of information

**Facts, dates and the order of a life or a place's history**

- Wikipedia: read the article, then open the sources its footnotes cite, and take each fact you will use from the cited
  source itself.
- Britannica, and the national biographies: the Oxford Dictionary of National Biography for a British person, American
  National Biography for an American one.
- The subject's own website, and the official pages of a place: its government, UNESCO for a heritage site, a national
  park's own site.
- Obituaries and long profiles in large newspapers: The New York Times, The Guardian, the BBC, The Washington Post,
  The Times, the Los Angeles Times. For a film or TV person, also Variety and The Hollywood Reporter.
- For a natural place or a disaster: the national geological and weather services (the USGS, NOAA) and NASA's Earth
  Observatory, for how it works and what was measured.

**A body of work (films, songs, books)**

- Wikipedia's filmography or discography, checked against IMDb for film and TV credits, Discogs for records and
  WorldCat for books. Take only the titles and the years from these lists. Take what a work is about from its own
  article.

**Personal stories, motives and turning points**

- The subject's own long interviews: the Television Academy Foundation's "The Interviews" for TV people, NPR's Fresh
  Air, BBC radio and TV interviews, long print interviews (The Guardian, Rolling Stone, The Paris Review).
- Their memoir or autobiography: Google Books and the Internet Archive's lending library show its pages.
- Their talks and speeches, such as a university address or a TED talk.

**Quotations**

- Wikiquote lists quotations with their source. Open that source and take the words from there, never from Wikiquote
  alone.
- The interviews and books above.

**Media free to reuse**

- Wikimedia Commons: photos, film clips and sound, each with its licence on its file page.
- Openverse: photos and sound from Flickr, Wikimedia and other collections, filtered by licence.
- Flickr: photos under Creative Commons, and The Commons, photos with no known copyright restrictions.
- The Internet Archive: films, TV and radio recordings, home movies, books. The licence there is what the uploader typed:
  a film studio's film or a broadcast that somebody else put there is not free.
- The Library of Congress: photos and recordings. Use only an item whose rights statement says no known restrictions.
- The US National Archives catalogue, DVIDS (the US military's photos and films), NASA and NOAA: works of the US
  government, mostly in the public domain.
- Europeana, and the national libraries and archives of the subject's own country.
- YouTube filtered to the Creative Commons licence, and the subject's own channels.

Read each item's licence or rights statement on the item's own page, never the collection's general statement. A
collection that says "free images" can still hold one item under copyright.

## How you write a search query

Write several queries for each question, in several formats, and send each to every site that holds that kind of
information.

**Words**

- The full name in quotation marks: `"Patrick Stewart"`. Then every other name: the birth name, a stage name, a
  nickname, the spelling in the subject's own language.
- The name with what you look for: `"Patrick Stewart" interview`, `"Patrick Stewart" obituary`, `"Patrick Stewart"
  memoir`, `"Patrick Stewart" "in his own words"`, `"Patrick Stewart" recalled`.
- The name with a year or an event: `"Patrick Stewart" 1966`, `"Patrick Stewart" "Star Trek" audition`.
- A place with a year, an event or a kind of picture: `"Lake Nyos" 1986`, `"Lake Nyos" aerial`.
- Words in the subject's own language, for a subject from a country that does not speak English: its newspapers and
  archives are searched in that language.

**Operators of a web search engine**

- `site:` keeps one site: `site:theguardian.com "Patrick Stewart" interview`.
- `-` drops a word: `"Patrick Stewart" -wiki`.
- `filetype:pdf` finds documents: programmes, reports, scanned papers.
- `before:` and `after:` keep a time span: `"Patrick Stewart" after:2015-01-01 before:2015-03-31`.

**Each archive's own search**

- Wikimedia Commons, in its search box or its API (`list=search` with `srnamespace=6`): `"Patrick Stewart"
  filetype:video`, `"Patrick Stewart" filetype:audio`, `"Patrick Stewart" filetype:bitmap`, `incategory:"Patrick
  Stewart"`, and `deepcat:"Patrick Stewart"`, which also finds the files of every sub-category (by year, by event, by
  work). `deepcat:` also brings files of the works that do not show the subject, so look at each one.
- Openverse's API: `https://api.openverse.org/v1/images/?q=Patrick%20Stewart&license_type=commercial,modification`,
  and the same with `/v1/audio/`. Read every page of results, never only the first.
- The Internet Archive's advanced search: `title:("Patrick Stewart") AND mediatype:(movies OR audio)`, then the same
  with `subject:` and `creator:` in place of `title:`. A name searched in all fields brings every item whose description
  mentions it once (about 1,000 hits for one actor, mostly about others); in the title it brought about 100. Then add
  `AND licenseurl:*creativecommons*` and `AND licenseurl:*publicdomain*`, and open each candidate's page.
- Flickr, the largest collection Openverse holds, searched directly with its licence filter:
  `https://www.flickr.com/search/?text=Patrick%20Stewart&license=2%2C3%2C4%2C5%2C6%2C9`.
- YouTube filtered to Creative Commons:
  `https://www.youtube.com/results?search_query=Patrick+Stewart+interview&sp=EgIwAQ%253D%253D`.
- The Library of Congress: `https://www.loc.gov/photos/?q=Patrick+Stewart`. The National Archives:
  `https://catalog.archives.gov/search?q=Patrick%20Stewart`. DVIDS: `https://www.dvidshub.net/search?q=Patrick+Stewart`.

## When a site refuses you or shows nothing

A refused query is no search: never count that site as searched until one of these routes has answered.

- **"Too busy" or "too many requests":** wait, then send the same query again more slowly. When the site says how long
  it blocks you (Openverse can block an address for about a day), search what it collects directly: Wikimedia Commons
  and Flickr hold most of Openverse's photos.
- **A page that refuses a fetch (403, a "verify you are human" page) or loads empty:** many archives (the Library of
  Congress, the National Archives, DVIDS) build their results in the browser or refuse scripts. Open the page in a
  browser tool when you have one. Without one, find the same items through a web search with `site:loc.gov`,
  `site:catalog.archives.gov` or `site:dvidshub.net` and the subject's name, and open each item's own page.
- **A newspaper page that refuses you:** open its copy in the Wayback Machine, `https://web.archive.org/web/2015/<the
  page's address>`, or find the same story in another newspaper or a news agency.
- **Wikipedia's footnotes you cannot see:** read the article's source text,
  `https://en.wikipedia.org/w/index.php?title=Patrick_Stewart&action=raw`, where each `<ref>` holds the cited page's
  address and title.

## How far you trust a source

- Trust the subject's own words and documents most, then large newspapers and national biographies, then
  encyclopedias. A fan site, a forum or a page of quotes without sources is never a source.
- Take a quotation from the page's own text only. A web tool that returns a summary of a page changes words and speakers,
  so get the text itself with a command and find the words in it: `curl -sL -A "Mozilla/5.0" "<address>" | sed
  's/<[^>]*>/ /g' | grep -i -B3 -A3 "<some of the words>"`. Read the sentences round them for who says it and to whom, and
  write those sentences into the research beside the quotation. ❌ "She said: take the rejection and go on", for a line of
  a letter somebody wrote to her. When the page does not open this way, take the quotation from another page that holds
  it, or leave it out.
- Take a fact that only one source holds as reported: "The Guardian reported that ...".
- Write each source's date beside the fact. When two sources disagree (a year, an age), search for a third, and say
  which one you followed and why.

## Keep a record of every search

For every site, write down the queries you sent, how many results you read, and what you took from it (facts, photos,
clips, interviews, sound), or "nothing usable" with the reason. A site with no record was not searched. Without this
record nobody can tell a search of one site from a search of all of them, and the next person searches the same places
again.
