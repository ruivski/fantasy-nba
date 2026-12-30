# Fantasy NBA assistant

English | [Português](README.pt.md)

A daily assistant for my private ESPN fantasy basketball league with five friends. It reads my team every day and messages me on Discord with what is worth doing and how my players did the night before.

In fantasy basketball, each of us manages a team of real NBA players and scores points from what they do in real games. Our league has a weekly limit on how many games count, so the hard part is choosing which ones to use.

![Example Discord alert with three parts: a lineup change, a player to pick up, and a warning that a team will go over the weekly game limit](docs/alert.png)

*Text written by the program, with invented players and teams. The program speaks Portuguese because its users do.*

**[See an example week](https://ruivski.github.io/fantasy-nba/)** (in Portuguese, with an invented league).

## What it does

- **Lineup:** tells me when someone on my bench should be starting today.
- **Pick-ups:** finds the best free agent to add, and who to drop for them.
- **Game limit:** counts the games of all six teams and writes a warning for our group chat when one is about to go over. The league manager used to count them by hand.
- **Weekly duel:** the points I am expected to finish with, against my opponent, next to how wrong that forecast usually is at that point of the week.
- **Scout:** a few lines on who had a great night and who is in a slump, and whether they lost minutes. It only suggests a swap when the numbers for the week already support it.

It only reads from ESPN. I make every move myself.

![Example table of games used by six teams, with one team going over the limit of 34](docs/limit.png)

*Games used until yesterday, starters playing today, and the total for each team. Team B goes over by one. Invented data.*

## How it works

```mermaid
flowchart TB
    A[ESPN<br>league, schedule, player games] --> B[Check the data<br>and compute points]
    B --> C[Predict points<br>for each game]
    C --> D[Pick the best games<br>that fit the week]
    D --> E[Compare the week<br>with and without each pick-up]
    E --> F{Worth a<br>message?}
    F -->|yes| G[Discord]
    F -->|no| H[Stay quiet]
```

- **Prediction:** points per minute over the season, times expected minutes. Expected minutes move with the last five games and with important teammates being out. The result is adjusted for the opponent.
- **Choosing games:** it goes from the best predicted game to the worst and keeps each one that still fits the positions and the weekly limit, moving players between positions when needed. For this kind of problem (a matroid), that simple method gives the best possible total for those predictions.
- **Value of a pick-up:** the best week with the new player minus the best week without them. A game that would stay on the bench is worth nothing.
- **Missing data is an error, never a zero.** A wrong total is harder to notice than a crash.

A scheduled GitHub Actions job runs it once a day during the season. The job lives in a separate private repository, together with my league's data and the ESPN login. If the program fails, it says so on Discord. On the first day of each week it always sends a message, so a long silence means something is broken.

## What I measured

**Do the points match ESPN's?** Yes, in the nine weeks that had finished when I checked: 1,903 player games, 54 team totals and 27 winners, with no differences. This shows the league rules are implemented correctly. It does not show that ESPN's own data is right.

**Is the prediction any good?** It is slightly better than using the season average. I tuned it on days 1 to 47 of the season and measured it on days 48 to 69 (1,337 games):

| Prediction | Average error per game, in points |
|---|---|
| Last five games | 9.49 |
| Season average | 8.99 |
| This project | **8.87** |

That is about 1% better than the season average. It is also a little optimistic: the test knew which teammates would miss each game, and I used the same test days for several choices.

**Does the limit warning work?** Replayed on those nine weeks, it caught all 8 times a team went over and gave 4 false alarms. The replay used each day's final lineup, so real use may miss more.

**Is a slump a reason to drop someone?** I could not show it. I looked at 163 cases of a player in a slump. In the next five games, those who had lost minutes scored 3% less than those who had not, compared with their own averages. That could be chance (95% interval: 10% less to 4% more), so the scout describes a slump but doesn't use it as advice.

**Can it give me a chance of winning the week?** Not a good one. I replayed 27 finished matchups day by day. The percentage was no better than a simple sum with season averages (Brier score 0.183 against 0.178, lower is better), and it was overconfident. So the duel shows the expected point difference and its usual error instead.

## Limits

- I can't say yet whether following the advice wins more games. The daily job was set up on 28 December 2026, and it saves every suggestion before the games so I can check them later.
- ESPN has no official API for this. If they change something, the program stops with an error until it is fixed. All ESPN access is in [one file](src/fantasy_nba/espn.py).
- Some values are guesses I haven't measured, such as a 50% chance of playing for a player whose status today is uncertain.
- It is built for our league's rules. I haven't tried it on another league.

## Running it

You need [uv](https://docs.astral.sh/uv/), which also installs the right Python version. The tests need no account and no network:

```
git clone https://github.com/ruivski/fantasy-nba.git
cd fantasy-nba
uv run pytest
```

To use it with a league, copy `.env.example` to `.env` and fill it in. The ESPN cookies work like a password, so keep that file to yourself.

| Command | What it shows |
|---|---|
| `uv run fantasy semana` | This week's matchup, my team and the best free agents |
| `uv run fantasy limite` | Games used by each team |
| `uv run fantasy plano` | My best games until the end of the week |
| `uv run fantasy troca` | The best pick-up today |
| `uv run fantasy duelo` | Who should win the week, and by how much |
| `uv run fantasy exportar` | Writes my real week for the page, on this computer only |
| `uv run fantasy olheiro` | How my players did last night |
| `uv run fantasy aviso` | Today's alert, without sending it |
| `uv run fantasy prova` | Our points compared with ESPN's |

`troca`, `olheiro` and `aviso` also need a file called `intocaveis.txt`, with one name per line: the players I never want to drop.

The example page is in `web/` and needs [Node.js](https://nodejs.org/) 24: `npm ci`, then `npm run dev`. After `fantasy exportar`, `npm run dev` shows the real league; the published page always uses the invented one. It only shows a data file; all the calculations stay in Python.

## How AI was used

Claude Code wrote almost all of the code, and most commits list it as co-author. The first version was built in one day, 28 December 2026, which is why the history is so compressed.

My part was choosing the problem, making the decisions and testing the result on my own league. [DECISOES.md](DECISOES.md) (in Portuguese) records each decision with its alternatives and reasons, including the ideas that were measured and rejected.

## Built with

Python 3.14, with `requests` and `python-dotenv` as the only runtime dependencies. The page uses React, TypeScript and Vite. Checked with pytest, mypy in strict mode and ruff on every pull request.
