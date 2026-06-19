# F1 Race History

A personal project for exploring and visualizing Formula 1 race history: results, qualifying, sprints, tyre strategies,
and championship standings.

## Data sources

This project does **not** collect or scrape any data itself. All data is retrieved from two independent,
community-run APIs:

- **[Jolpica-F1](https://github.com/jolpica/jolpica-f1)**: race, qualifying, and sprint results
  (the community successor to the Ergast API).
- **[OpenF1](https://openf1.org)**: tyre stint data and team colours (available from the 2023 season onward).

All rights to the underlying data and to those services belong to their respective providers.
Please consult and respect each provider's terms of use and rate limits if you run this project yourself.

## Disclaimer

This is an **unofficial, non-commercial, personal/educational project**. It is **not associated with, endorsed by,
or affiliated with** Formula 1, the FIA, Formula One Management, Formula One Licensing BV, any Formula 1 team, or any
related entity.

"F1", "FORMULA 1", "Grand Prix", and related names, logos, and marks are trademarks of their respective owners and
are used here only descriptively, to refer to the sport. No claim of ownership is made over any such marks,
nor over the data provided by the sources listed above.

This project is provided as-is, for private use, with no affiliation to the official championship.

## Tech stack

- Backend: Python, SQLModel / SQLAlchemy, FastAPI, PostgreSQL, `uv`
- Frontend: React, Vite, TypeScript
- Data: Jolpica-F1 and OpenF1 (see above)
