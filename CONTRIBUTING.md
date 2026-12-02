# Contributing to Ragdesk

Thanks for helping! Every contribution counts, including bug reports, docs fixes and translations.

## Good places to start

- Issues labelled [**good first issue**](https://github.com/abhimanyu-singh-rajawat/ragdesk/labels/good%20first%20issue) are small and well-described.
- Have a question? Ask in [Discussions](https://github.com/abhimanyu-singh-rajawat/ragdesk/discussions) instead of opening an issue.

## Development setup

```bash
git clone https://github.com/abhimanyu-singh-rajawat/ragdesk.git
cd ragdesk
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

The UI in `web/` is plain HTML/CSS/JS with no build step: edit and refresh the page.

## Pull requests

1. Fork the repo and create a branch, e.g. `feat/xlsx-support`.
2. Keep changes focused. One feature or fix per pull request.
3. Describe what you changed and how you tested it. Add a screenshot for UI changes.
4. Never commit `.env`, API keys or private documents.

By contributing, you agree that your contribution is licensed under the MIT License.
