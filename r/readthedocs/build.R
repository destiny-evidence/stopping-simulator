# Builds the pkgdown site of buscarR into the output directory of Read the Docs.
# r/.readthedocs.yaml runs it from the repository root.
pkgdown::build_site(
  "r",
  override = list(
    destination = file.path(Sys.getenv("READTHEDOCS_OUTPUT"), "html")
  )
)
