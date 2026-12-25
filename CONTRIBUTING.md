# Contributing

- Keep provider-specific behavior inside `app/providers/`.
- Keep scene, asset and project data explicit and serializable.
- Never silently turn a failed video search into a still-image slideshow.
- Add tests for new pipeline behavior and failure paths.
- Keep API keys in `.env`; never commit secrets or generated media.
- Preserve source and license metadata for every third-party asset.
- Prefer small, reviewable pull requests.
