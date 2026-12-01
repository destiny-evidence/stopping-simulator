// − and + buttons for the number inputs of a form, which step the value by the input's step.
// Holding a button repeats the step; inputs without a maximum speed up to 10 steps at a time.

const icon = (shape) =>
  '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.4" ' +
  `stroke-linecap="round" aria-hidden="true">${shape}</svg>`;
const MINUS = icon('<line x1="5" y1="12" x2="19" y2="12"/>');
const PLUS = icon('<line x1="5" y1="12" x2="19" y2="12"/><line x1="12" y1="5" x2="12" y2="19"/>');

/**
 * Steps an input and reports the change as an input event.
 * An empty input starts from its placeholder.
 * @param {HTMLInputElement} input
 * @param {number} n Number of steps, negative to step down.
 */
function step(input, n) {
  if (input.value === "" && input.placeholder) input.value = input.placeholder;
  try {
    if (n > 0) input.stepUp(n);
    else input.stepDown(-n);
  } catch {
    return;
  }
  input.dispatchEvent(new Event("input", { bubbles: true }));
}

/**
 * @param {HTMLInputElement} input
 * @param {1 | -1} dir
 * @param {string} name
 */
function button(input, dir, name) {
  const b = document.createElement("button");
  b.type = "button";
  b.tabIndex = -1;
  b.className = `step ${dir > 0 ? "up" : "down"}`;
  b.setAttribute("aria-label", `${dir > 0 ? "Increase" : "Decrease"} ${name}`);
  b.innerHTML = dir > 0 ? PLUS : MINUS;
  let timer = 0;
  let count = 0;
  const repeat = () => {
    count++;
    step(input, dir * (count > 15 && !input.max ? 10 : 1));
    timer = setTimeout(repeat, 70);
  };
  b.addEventListener("pointerdown", (evt) => {
    evt.preventDefault();
    count = 0;
    step(input, dir);
    timer = setTimeout(repeat, 400);
  });
  for (const type of ["pointerup", "pointerleave", "pointercancel"]) {
    b.addEventListener(type, () => clearTimeout(timer));
  }
  return b;
}

/**
 * Adds − and + buttons to each `.field` of a form that holds a number input.
 * @param {HTMLFormElement} form
 */
export function addSteppers(form) {
  for (const field of form.querySelectorAll(".field")) {
    const input = field.querySelector('input[type="number"]');
    if (!(input instanceof HTMLInputElement)) continue;
    const label = field.closest(".row")?.querySelector("label:not(.field)");
    const name = label?.textContent?.trim() || input.name;
    field.prepend(button(input, -1, name));
    field.append(button(input, 1, name));
  }
}
