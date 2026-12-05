# conformance.json is a copy of spec/conformance.json, buscarpy's values;
# CI fails when the two differ.
spec <- jsonlite::fromJSON(
  test_path("conformance.json"),
  simplifyVector = FALSE
)

# A data.frame of the first n labels screened out of N documents
screened_df <- function(labels, N) {
  n <- length(labels)
  data.frame(
    relevant = c(labels, rep(NA, N - n)),
    seen = c(rep(1, n), rep(0, N - n))
  )
}

test_that("calculate_h0 matches buscarpy on the label sequences", {
  for (s in spec$sequences) {
    labels <- as.integer(strsplit(s$labels, "")[[1]])
    for (h in s$h0) {
      df <- screened_df(labels[seq_len(h$n)], s$N)
      expect_equal(
        calculate_h0(df, recall_target = h$recall_target),
        h$p,
        tolerance = 1e-9,
        label = paste(s$name, h$n, h$recall_target)
      )
    }
  }
})

test_that("calculate_h0 matches buscarpy on runs of irrelevant records", {
  for (r in spec$irrelevant_run) {
    labels <- c(rep(1, r$relevant), rep(0, r$run))
    N <- r$N - r$screened + r$relevant + r$run
    expect_equal(
      calculate_h0(screened_df(labels, N), recall_target = r$recall_target),
      r$p,
      tolerance = 1e-9,
      label = paste(r$N, r$screened, r$relevant, r$run, r$recall_target)
    )
  }
})
