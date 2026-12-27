# autoref-py

![tests](https://github.com/junamat/autoref-py/actions/workflows/tests.yml/badge.svg)
[![codecov](https://codecov.io/gh/junamat/autoref-py/graph/badge.svg)](https://codecov.io/gh/junamat/autoref-py)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)
![python](https://img.shields.io/badge/python-3.11%2B-blue)

autoref-py is an automatic referee for online tournaments of [osu!](https://osu.ppy.sh), a rhythm game where players compete for the highest score on a song.

Tournament matches normally need a person in the chat room to run them: track whose turn it is to choose or ban a song, start each round, read the results and announce the score. This project does that work. A bot joins the match chat and applies the rules, while a web dashboard lets a human referee follow the match, confirm decisions or take over. Results are saved to a database and turned into rankings and charts.

**Built with:** Python, asyncio, FastAPI, WebSockets, SQLite, pandas, matplotlib and plain JavaScript. Tested with pytest and checked with ruff and mypy in GitHub Actions.

## What it does

**Runs matches**

- **Bracket matches**: two teams roll for order, then protect, ban and pick maps until one side wins, with a tiebreaker if needed.
- **Qualifiers**: every map in the pool is played in order, once or several times.
- **Voted qualifiers**: players vote for the next map.
- **Recovery**: match state is saved as it changes. If the connection drops, the server retries; after a restart, a referee can resume the match from the dashboard.

**Keeps a human in control**

| Mode | Behaviour |
|---|---|
| `auto` | The bot runs the match by itself. |
| `assisted` | The bot tracks the match and proposes each step; the referee confirms it. |
| `off` | The referee drives the match with commands. |

Anyone in the match chat can type `!panic` to switch to `off` immediately.

**Web app**

- Live match view with chat, score, map pool and timeline
- Match creation, with scheduled starts and reusable templates
- Map pool builder
- Import of past matches from an osu! match link
- Statistics page with 11 ranking methods and charts for players, teams and maps
- Sign-in with an osu! account, and three roles: host, referee and player

## Getting started

Requires Python 3.11 or newer.

```bash
git clone https://github.com/junamat/autoref-py
cd autoref-py
python -m venv .venv && source .venv/bin/activate
pip install -e ".[all]"
```

Smaller installs are available: `pip install -e .` for the match engine alone, or the `web`, `plots`, `pp` and `dev` extras described in [`pyproject.toml`](pyproject.toml).

### Run the web app

1. Create an OAuth application in your [osu! account settings](https://osu.ppy.sh/home/account/edit) with the callback URL `http://localhost:8080/api/auth/callback`.
2. Create a `.env` file in the project folder:

   ```
   CLIENT_ID=...
   CLIENT_SECRET=...
   ```

3. Start the server:

   ```bash
   python server.py
   ```

4. Open <http://localhost:8080/login> and sign in. The first person to complete setup becomes the host, so do this before exposing the server to a network.
5. To run matches, add your osu! IRC username and password on the `/account` page. The bot uses them to join the match chat.

### Run a match from a script

`run_bracket.py`, `run_qualifiers.py` and `run_voted.py` are complete examples that run one match without the web app. Edit the map pool, rules and players in the file, add `BANCHO_USERNAME` and `BANCHO_PASSWORD` (your osu! IRC credentials) to `.env`, then:

```bash
AUTOREF_MODE=assisted python run_bracket.py
```

`run_mp_import.py` imports finished matches from the command line.

## Configuration

Match defaults, timers, host and port can be edited on the `/settings` page. They are stored in the database; a new host or port takes effect after a restart.

| Variable | Purpose |
|---|---|
| `CLIENT_ID`, `CLIENT_SECRET` | osu! API and sign-in |
| `BANCHO_USERNAME`, `BANCHO_PASSWORD` | osu! chat (IRC) account used by the example scripts. Matches created in the web app use the referee's own, from `/account` |
| `AUTOREF_HOST`, `AUTOREF_PORT` | Address of the web app, `0.0.0.0:8080` by default |
| `BASE_URL` | Public address of the web app, used to build the sign-in callback URL |
| `DATA_DIR` | Folder for the server's database and cached data. By default, `matches.db` goes in the current folder and the rest in `~/.cache/autoref` |

`CLIENT_ID`, `CLIENT_SECRET` and `BANCHO_PASSWORD` are read from the environment on every start and never written to the database. Changing them on the settings page only lasts until the server restarts. The other settings are read from the environment on the first start only; the full list is in [`autoref/core/config.py`](autoref/core/config.py).

The IRC password that each referee enters on `/account` is stored in the database without encryption. Keep `matches.db` private.

## How it is organised

```
autoref/
  core/          Match engine: rules, chat lobby, scoring, statistics, database
  controllers/   One class per match type: bracket, qualifiers, voted qualifiers
  web/           FastAPI routes, response formats and the JavaScript frontend
  plots/         One module per chart
  factory.py     Builds a match from a plain dictionary
  client.py      Creates the osu! API client
tests/           pytest suite, runs without network access
server.py        Starts the web app
run_*.py         Example scripts
```

`core/` does not depend on the web layer, so matches can run from a script, the web app or another interface. A new match type is a subclass of `AutoRef` in `controllers/`. [CONTRIBUTING.md](CONTRIBUTING.md) has the detailed layout and architecture rules.

## Development

These are the checks that run in CI:

```bash
ruff check autoref/ tests/
mypy autoref/
pytest tests/ --cov=autoref
```

## Status

This is a personal project, still in development. Known limits and next steps:

- Bracket matches support two teams. More teams need a custom subclass.
- Statistics can be filtered by map pool and round, but not yet compared across different pools.
- A Discord interface is planned.

## License

See [LICENSE](LICENSE).
