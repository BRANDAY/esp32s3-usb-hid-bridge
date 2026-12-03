# Command reference

The board reads **one command per line** from its virtual COM port (USB CDC, 115 200 baud; a line ends with `\n`,
`\r\n` works too). The first word is the command, the rest is its argument. Lines longer than 240 characters are dropped.
Send `help` to the board for the same list.

## Replies

| Reply | Meaning |
|---|---|
| `OK: <what was done>` | The command ran. The RGB LED blinks green. |
| `ERR: <why not>` | The command was refused (bad argument, `disarm`ed, scheduler full). The RGB LED blinks red. |
| `pong` | Answer to `ping`. |

## Keyboard

| Command | Action |
|---|---|
| `type <text>` | Type a string (US layout, ASCII) |
| `key <name>` | Tap a key or modifier: `enter esc tab space bksp del ins up down left right home end pgup pgdn caps f1..f12 ctrl shift alt win` |
| `combo <a>+<b>+…` | Key combo, e.g. `combo ctrl+c`, `combo ctrl+alt+del`, `combo win+r` |
| `keydown <name>` | Press and hold one key |
| `keyup <name>` | Release **one** key (not everything) — enables e.g. hold-and-tap |
| `hold <name>` | Hold one key (until `unhold` or the deadman timer) |
| `hold <name> <ms>` | Hold, then auto-release after `ms` (non-blocking, `1..600000`) |
| `seq <k1> <k2> …` | Tap each key in order, 12 ms gap |
| `unhold` | Release everything held |

## Mouse

| Command | Action |
|---|---|
| `move <dx> <dy>` | Relative move, each `-32767..32767` |
| `moveto <x> <y>` | Absolute move, `x,y = 0..32767` (immune to pointer acceleration) |
| `park` | Cursor to top-left corner `(0,0)` |
| `click [btn]` | Click `left` (default), `right`, or `middle` |
| `dblclick [btn]` | Double-click |
| `down <btn>` / `up <btn>` | Press / release a mouse button |
| `mousehold <btn> <ms>` | Press, auto-release after `ms` (non-blocking, `1..600000`) |
| `scroll <n>` | Scroll wheel (`+` up, `-` down), `-32767..32767` |

`moveto` and `park` use an **absolute-positioning HID mouse** (like a graphics tablet): the cursor lands exactly at
the given point, unaffected by pointer acceleration. They address the **primary monitor** only (`0,0` is its top-left
corner, `32767,32767` its bottom-right).

## Service

| Command | Action |
|---|---|
| `arm` / `disarm` | Enable / block all input (`disarm` also releases everything). The board starts armed. |
| `ping` | Replies `pong` |
| `info` | Chip, USB interfaces, whether the host polls HID, armed state, held keys and buttons, uptime |
| `help` | The command list |

## Safety

- **Deadman.** If the board is armed and a key or button is held **with no pending timer**, everything is released
  after 5 s without a command. Any command, `ping` included, keeps an indefinite hold alive.
- **Timed holds** (`hold`/`mousehold <ms>`) always run to completion; the deadman leaves them alone.
- **No timing of its own.** The firmware executes commands as they come; delays, pauses and pacing are the host's job.

## Example session

```
type Hello from ESP32-S3
key enter
keydown shift
seq h e l l o
keyup shift
moveto 16384 16384
click
```
