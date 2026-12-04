// Helpers for charts drawn as SVG strings in pixels at the width of their container,
// so text keeps its size on small screens.

/** Width in pixels to draw an SVG at, from its parent element, at least 280. */
export const widthOf = (svg) => Math.max(280, Math.round(svg.parentElement.clientWidth));

/** Approximate width in pixels of a 12 px label. */
export const textWidth = (s) => 6.6 * s.length;

/** Escapes text for use inside SVG markup. */
export const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");

/** Linear map from the interval [d0, d1] onto [r0, r1]. */
export const linear = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);

/** Step of about span / n, rounded to 1, 2 or 5 times a power of ten. */
export function niceStep(span, n, min = 0) {
  const raw = Math.max(span / n, min, Number.MIN_VALUE);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const r = raw / mag;
  return (r <= 1 ? 1 : r <= 2 ? 2 : r <= 5 ? 5 : 10) * mag;
}

/** Multiples of step from lo to hi, rounded to remove floating-point noise. */
export function ticks(lo, hi, step) {
  const out = [];
  for (let i = Math.ceil(lo / step - 1e-9); i * step <= hi + 1e-9; i++) {
    out.push(Number((i * step).toPrecision(12)));
  }
  return out;
}

/** Calls redraw whenever the width of an element changes. */
export function onWidthChange(el, redraw) {
  let drawn = 0;
  new ResizeObserver(([entry]) => {
    const width = Math.round(entry.contentRect.width);
    if (width === drawn) return;
    drawn = width;
    redraw();
  }).observe(el);
}

/**
 * Shows a readout while the pointer is over an SVG and calls show with the pointer's
 * x position in SVG units, or hide when it leaves.
 */
export function track(svg, W, show, hide) {
  const at = (evt) => {
    const box = svg.getBoundingClientRect();
    show((evt.clientX - box.left) * (W / box.width));
  };
  svg.onpointermove = at;
  svg.onpointerdown = at;
  svg.onpointerleave = hide;
  hide();
}
