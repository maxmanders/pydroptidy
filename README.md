# pydroptidy

A Python package to clean up a Dropbox 'Camera Uploads' folder. Files are enumerated, and moved into folders based on
date information encoded in the filename.

## Development

Requires [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/). Run `just` to list the recipes:

- `just setup`: create the virtualenv
- `just test`: run the tests and lint
- `just format`: fix lint and formatting with ruff
- `just build`: build the Lambda package in `_build/lambda/pydroptidy.zip`
- `just add <package>` / `just lock`: change dependencies and update `uv.lock`

The justfile pins uv to PyPI, so `uv.lock` never records a private registry even if your shell points uv at one
(`UV_INDEX_URL`/`UV_DEFAULT_INDEX`). Change dependencies with `just add` and `just lock` rather than running `uv add`
or `uv lock` directly.

The CLI (`uv run pydroptidy --dry-run`) reads its Dropbox credentials from `DROPBOX_APP_KEY`, `DROPBOX_APP_SECRET`
and `DROPBOX_REFRESH_TOKEN`. The Lambda reads them from the Secrets Manager secret named by `DROPBOX_SECRET_ID`, a JSON
object with `app_key`, `app_secret` and `refresh_token` keys.

## Releasing and deploying

1. Publish a GitHub release with a new `vX.Y.Z` tag. The release workflow builds that version and uploads it to
   `s3://maxmanders-lambda-artifacts/pydroptidy/X.Y.Z/pydroptidy.zip`, attaches the zip to the release, and commits the
   version bump to `main`. Released versions can't be overwritten.
2. Deploy it by changing the pydroptidy version in
   [tf.maxmanders.co.uk](https://github.com/maxmanders/tf.maxmanders.co.uk). Merging to `main` there applies it.
