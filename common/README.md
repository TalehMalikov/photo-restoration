# Common

Cross-cutting infrastructure utilities that aren't domain concepts, but are reused by
multiple services' `infrastructure/` layers — AWS client factories, config loading,
and logging setup.

Nothing here should be imported by any `domain/` or `application/` layer. Only
`infrastructure/` and `presentation/` code should depend on `common/`.

Note: this package is deliberately not named `platform/` — that shadows Python's
standard library `platform` module once this directory is on `sys.path` (as it is
for pytest here), which breaks anything importing the real stdlib module.
