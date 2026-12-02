// Page inputs kept in the URL hash, so a page's state can be shared as a link.
// Pages use the same names for shared inputs: N (records), tau (target recall, %)
// and conf (confidence level, %).

/**
 * Writes the non-empty inputs of a form to the URL hash.
 * @param {HTMLFormElement} form
 */
export function writeHash(form) {
  const params = new URLSearchParams();
  for (const [name, value] of new FormData(form)) {
    if (typeof value === "string" && value !== "") params.set(name, value);
  }
  history.replaceState(null, "", `#${params}`);
}

/**
 * Resets a form and fills in the inputs named in the URL hash.
 * @param {HTMLFormElement} form
 */
export function readHash(form) {
  form.reset();
  const params = new URLSearchParams(location.hash.slice(1));
  for (const [name, value] of params) {
    const el = form.elements.namedItem(name);
    if (el instanceof HTMLInputElement || el instanceof HTMLSelectElement) el.value = value;
  }
}

/** Inputs that carry over between pages through the nav bar. */
const SHARED = ["N", "tau", "conf"];

/**
 * Points the links marked with data-page, in the nav bar and in the text, at their pages
 * with the shared inputs of a form in the hash, and the nav link to the current page
 * at the current URL.
 * @param {HTMLFormElement} form
 */
export function linkPages(form) {
  const params = new URLSearchParams();
  for (const name of SHARED) {
    const el = form.elements.namedItem(name);
    if (el instanceof HTMLInputElement && el.value !== "") params.set(name, el.value);
  }
  const hash = params.size ? `#${params}` : "";
  for (const a of document.querySelectorAll("a[data-page]")) {
    const link = /** @type {HTMLAnchorElement} */ (a);
    link.href =
      link.getAttribute("aria-current") === "page"
        ? location.href
        : link.href.replace(/#.*$/, "") + hash;
  }
}

/** Removes the hash from the URL. */
export function clearHash() {
  history.replaceState(null, "", location.pathname + location.search);
}

/**
 * Makes a button copy text to the clipboard and confirm it on its label for two seconds.
 * The button holds a `span` for its label and icons marked `data-state="idle"` and `"done"`.
 * @param {HTMLButtonElement} button
 * @param {() => string} text
 */
export function copyButton(button, text) {
  const label = /** @type {HTMLSpanElement} */ (button.querySelector("span"));
  const idle = label.textContent;
  let timer = 0;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(text());
      button.classList.add("done");
      label.textContent = "Copied";
    } catch {
      label.textContent = "Copying failed";
    }
    clearTimeout(timer);
    timer = setTimeout(() => {
      button.classList.remove("done");
      label.textContent = idle;
    }, 2000);
  });
}
