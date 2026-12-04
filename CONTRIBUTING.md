# Contributing

**Never put real health information, names or documents in this repository.**
This includes issues, pull requests, commits, logs and screenshots.
Use invented data to show a problem.
The folder `examples/` holds an invented record that you can use.

## How changes are made

The files in this repository are generated from a source kept by the maintainer.
A change that is merged only in this repository is overwritten by the next publish.
So the maintainer copies accepted changes into the source by hand.
Your pull request may be closed instead of merged. The change is still used if it was accepted.

## Issues

- Search the existing issues before you open a new one.
- Use one of the issue forms.
- Report a security problem privately. See [SECURITY.md](SECURITY.md).

## Pull requests

- Fork this repository only to suggest a change. Never put your own record in a fork. A fork of a public repository is public.
- Create your branch from `main`.
- Make one change in each pull request.
- Update the documents if your change needs it.

## Tests

Run the tests before you open a pull request:

```bash
uv run pytest -q
```

## Code style

- Follow the settings in `.editorconfig`.
- Manage Python with `uv`.
