// Reyk specimen, 2048 × 1024. Build with scripts/build_specimen.py.
// At 72 ppi, 1pt = 1px.

#set page(width: 2048pt, height: 1024pt, margin: 0pt, fill: rgb("#e6e6e6"))
#set text(
  font: "Reyk",
  fill: black,
  fallback: false,
  top-edge: "baseline",
  bottom-edge: "baseline",
)

// Place a single line of text with its baseline starting at (x, y).
#let line-at(x, y, size, weight, body) = place(
  top + left,
  dx: x,
  dy: y,
  box(text(size: size, weight: weight, body)),
)

#line-at(74.954pt, 356.33pt, 360pt, 800)[Reyk]
#line-at(98.957pt, 933.023pt, 32pt, 400)[A hardy sans-serif by Noah Burney]

// One line per weight, Thin to Black.
#let cities = (
  "Berlin / São Paulo /",
  "Medellín / Zürich /",
  "Chicago / Lagos /",
  "Oslo / Hong Kong /",
  "Tokyo / Paris /",
  "Accra / New York /",
  "Helsinki / Praha /",
  "Nairobi / Seoul /",
  "Reykjavík",
)
#for (i, names) in cities.enumerate() {
  line-at(1153.581pt, 164.957pt + i * 96pt, 76pt, (i + 1) * 100, names)
}
