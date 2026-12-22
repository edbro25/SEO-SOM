# SEO-SOM

A research platform that leverages SEO and various integrations to uncover Serviceable Obtainable Markets (SOM).

> **Status:** early sandbox. Every opportunity, search volume and score in it is simulated.

![SEO-SOM dashboard showing monthly searches compared with the year before, average scores by source, and the ranked top 10 opportunities](assets/dashboard.png)

## Mission

Discover evidence-backed business and product opportunities worth pursuing, in any industry or product category, based on search parameters the user defines.

You set the objective, such as "underserved B2B markets" or "household products with growing demand". SEO-SOM then adapts its research methods and sources to that objective, and returns ranked opportunities with the evidence behind them.

## Try the sandbox

You need Python 3.11 or later.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/uvicorn seo_som.main:create_app --factory --port 8000
```

- **Dashboard:** http://localhost:8000
- **API docs:** http://localhost:8000/docs

The dashboard shows search volume, what each source contributed, and the top 10 opportunities. Rule out anything you won't act on with ×, and the next one moves up. Settings holds your profile, research connectors and Google Sheets export.

The sandbox has no login, so run it only on your own computer. It never asks for API keys, and the Google Sheets export is simulated. The CSV download is a real file.

## How it works

The API comes first: the dashboard uses the same endpoints as any other client.

| File | Job |
|---|---|
| `seo_som/main.py` | API endpoints |
| `seo_som/models.py` | Request and response shapes |
| `seo_som/connectors.py` | Research sources, and which ones each objective uses |
| `seo_som/scoring.py` | Turns evidence into scores |
| `seo_som/research.py` | Filters and ranks opportunities, and estimates SOM |
| `seo_som/sample_data.py` | Invented sample opportunities |
| `seo_som/static/` | Dashboard |

Six criteria are scored from 1 to 5 and weighted equally. A criterion with no evidence is left out of the score and lowers confidence.

To add a real source, write a class with the same `fetch` method as `SimulatedSource` and return it from `source_for`.

Run the tests with `.venv/bin/pytest`.

## Contributing

Bug reports and ideas are welcome, but outside code isn't being accepted yet. See [how to contribute](CONTRIBUTING.md). Report security problems [privately](SECURITY.md).

## License

Copyright (C) 2026 edbro25

SEO-SOM is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0-only). You may use, modify, and share it, including commercially, under the terms of that license. If you distribute a modified version or let users interact with one over a network, you must offer those users its source code under the same license.

For use outside the terms of the AGPL, [ask about a commercial license](https://github.com/edbro25/SEO-SOM/issues/new?template=commercial-license.yml). That form is public, so leave out contact details and anything confidential.
