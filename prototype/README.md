# Salón de Juegos · frontend prototype

The selected tabletop design, using plain HTML, CSS and JavaScript. From the repository root:

```sh
python -m http.server 4173 --bind 127.0.0.1 --directory prototype
```

Open http://localhost:4173.

The local demo includes simulated sign in/register/sign out, nickname, English/Spanish, points and level, host and join parties, 2–20 configurable and reorderable rounds, waiting room and code, game and session results, cancellation, suspension and resumption. Use `DEMO24` to join a sample party. Play both seats on one device.

Memory uses six or eight pairs. Connect 4 uses a 6×7 board with sun/moon or circle/diamond tokens. Wins award three points and draws one per player; intermediate starts at 10 and advanced at 25.

Progress persists in localStorage. Authentication and multiplayer are simulated locally. All illustrations are original CSS compositions.
