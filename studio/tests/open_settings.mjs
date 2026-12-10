// A tool's form keeps the settings the scene leaves alone behind "More settings". A test that checks those settings opens
// each fold once, as it appears, so every box is there as it was.

// Call before the page opens the project: the script runs on every page loaded after the call.
export async function openMoreSettings(page) {
  await page.addInitScript(() => {
    const openFolds = () => {
      for (const part of document.querySelectorAll("details.field-more:not([data-seen])")) {
        part.dataset.seen = "";
        part.open = part.open || part.querySelector(":scope > summary").textContent === "More settings";
      }
    };
    new MutationObserver(openFolds).observe(document, {subtree: true, childList: true});
  });
}
