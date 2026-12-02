# xpeel — EPICS support for the Azenta Automated Plate Seal Remover (XPeel)

StreamDevice + asyn support for the Azenta (formerly Brooks / 4titude) XPeel
automated plate seal remover, controlled over its RS-232 remote interface,
typically through a serial terminal server.

## Layout

| Path | What |
|---|---|
| `xpeelApp/Db/xpeel.proto` | StreamDevice protocol (all device commands) |
| `xpeelApp/Db/xpeel.template` | Database: commands, status, errors, tape, settings |
| `xpeelApp/src/` | Example IOC binary (`xpeel`) |
| `iocBoot/iocxpeel/st.cmd` | Example startup script (terminal server) |
| `xpeelApp/opi/edl/xpeel.edl` | EDM engineering screen (macro `P`) |
| `tools/gen_edl.py` | Generates `xpeel.edl`; edit this and re-run rather than hand-editing |
| `tools/xpeel_sim.py` | TCP simulator of the device for testing without hardware |

## Build

Edit `configure/RELEASE` (or create `configure/RELEASE.local`) so that
`EPICS_BASE`, `ASYN` and `STREAM` point at your installations, then `make`.

## Hardware setup

Serial: **9600 baud, 8N1, no flow control**. With a terminal server (e.g. Moxa)
set those on the terminal-server port, then start the IOC with:

```sh
cd iocBoot/iocxpeel
P=BL99I-EA-XPEEL-01: XPEEL_HOST=<terminal-server-ip>:<tcp-port> ./st.cmd
```

For a local serial port use the commented `drvAsynSerialPortConfigure` block
in `st.cmd` instead.

To load into an existing IOC, add `asyn`, `stream` and `drvAsynIPPort`
dbds/libs, set `STREAM_PROTOCOL_PATH` to this module's `db/` directory, and:

```
drvAsynIPPortConfigure("XPEEL", "<ip>:<port>", 0, 0, 0)
dbLoadRecords("$(XPEEL)/db/xpeel.template", "P=BL99I-EA-XPEEL-01:,PORT=XPEEL")
```

Optional macros: `POLL` (status scan, default `5 second`), `TPOLL` (tape and
threshold scan, default `10 second`).

## EDM screen

```sh
edm -x -m "P=BL99I-EA-XPEEL-01:" xpeelApp/opi/edl/xpeel.edl
```

Command buttons hide while `BUSY` is set, so a second command can't be
queued during a peel. Regenerate after layout changes with
`python3 tools/gen_edl.py xpeelApp/opi/edl/xpeel.edl`.

## PVs

### Commands
Write `1` to start. `$(P)BUSY` is `Busy` until the device reports `*ready`.
Use a put-callback (`caput -c`, `pvput -w`, ophyd `set().wait()`) to block
until the command finishes. Result PVs (`ERRn`, `FAULT`, `SEAL:PRESENT`) are
already updated when the callback returns.

| PV | Device command | Notes |
|---|---|---|
| `PEEL` | `*xpeel:<set><time>` | uses `PEEL:SET` and `PEEL:ADHERE`; timeout 120 s |
| `SEALCHECK` | `*sealcheck` | result in `SEAL:PRESENT` (1 = seal still on) |
| `RESET` | `*reset` | home axes, advance fresh tape |
| `RESTART` | `*restart` | power-cycles the unit |
| `CONVEYOR:IN` / `CONVEYOR:OUT` | `*movein` / `*moveout` | out moves 7 mm per call |
| `ELEVATOR:UP` / `ELEVATOR:DOWN` | `*moveup` / `*movedown` | up moves 1.5 mm per call |
| `SPOOL:ADVANCE` | `*movespool` | advance tape 10 mm |

### Peel parameters
| PV | Values |
|---|---|
| `PEEL:SET` | `-2mm fast`, `-2mm slow`, `Default fast` (default), `Default slow`, `+2mm fast`, `+2mm slow`, `+4mm fast`, `+4mm slow`, `Custom` |
| `PEEL:ADHERE` | `2.5 s` (default), `5.0 s`, `7.5 s`, `10.0 s` |

### Status
| PV | Meaning |
|---|---|
| `STAT:POLL` | status poll; its alarm (TIMEOUT/INVALID) is the **comms-lost indicator** |
| `BUSY` | a command is in progress |
| `ERR1`..`ERR3`, `ERRn:MSG` | error codes / text from the last `*ready` |
| `FAULT` | 1 (MAJOR) if any code is a real fault |
| `TAPE:WARN` | 1 (MINOR) if a low-tape warning (codes 20/21) is present |
| `TAPE:SUPPLY`, `TAPE:TAKEUP` | de-seals left on supply / room on take-up (alarm <30, <10) |
| `VERSION` | firmware version |

### Settings
| PV | Meaning |
|---|---|
| `PLATECHECK` | `Yes`/`No`: refuse to peel if no plate is detected |
| `SEAL:THRESHOLD_RBV` | seal sensor threshold |
| `SEAL:THRESHOLD_HIGHER`, `SEAL:THRESHOLD_LOWER` | set threshold (0–999), seal detected if reading is above / below it |

## Testing without hardware

```sh
python3 tools/xpeel_sim.py --port 4001 --peel-time 5
cd iocBoot/iocxpeel && XPEEL_HOST=127.0.0.1:4001 ./st.cmd
```

By default the simulator reproduces the real unit byte-for-byte (telnet
negotiation, CR NUL LF endings, blank tape counts). Add `--tape-count` to
report tape numbers, or `--raw` for a plain TCP port.

The simulator also accepts `*simerr:NN` (inject error code), `*simseal`
(put a sealed plate back) and `*simmute:1|0` (stop/resume replying) on a
second TCP connection.

## Protocol status

The protocol was first derived from the AD-SDL
[brooks_xpeel_module](https://github.com/AD-SDL/brooks_xpeel_module) Python
driver, then checked against a real unit (firmware 2.11, behind a
telnet-mode terminal server) on 2026-12-02 with **read-only** queries.

**Confirmed on the real unit**

- `*stat` and `*version` send no `*ack`; `*tapeleft` and `*sealstat` do.
- `*ready:` carries three two-digit codes (`*ready:00,00,00`).
- `*sealstat` replies `*ack`, `*seal:NNN`, `*ready`.
- The tape line has a leading space: ` *tape:<supply>,<take-up>`. On the test
  unit the counts were **blank** (` *tape:,`), so `TAPE:SUPPLY` and
  `TAPE:TAKEUP` read INVALID. The tape counter may need setting up on the
  front panel; the module handles both cases.
- An "Illegal command" code (05) latches until the next `*ready` reports it.
- In telnet mode the terminal server sends option negotiation on connect and
  ends lines with CR NUL LF. Both are handled with a plain TCP connection;
  setting the port to raw TCP is tidier but not required.
- The full IOC ran against the unit: version, status, errors and seal
  threshold all read correctly with no alarms.

**Not yet exercised on hardware** (only against the simulator): every
command that moves something (`PEEL`, `SEALCHECK`, `RESET`, `RESTART`, the
conveyor/elevator/spool moves), `PLATECHECK`, and the threshold setters.
Check these with a trace before relying on them:

```
asynSetTraceMask("XPEEL", 0, ERROR|DRIVER)
asynSetTraceIOMask("XPEEL", 0, ESCAPE)
```

1. The `*seal:NNN` echo from `*sealhigher`/`*seallower` is assumed to come
   between `*ack` and `*ready`, as for `*sealstat`.
2. `*restart` is assumed to send only `*ack` before rebooting.
3. `PEEL` timeout is 120 s, motion commands 30 s. Adjust in `xpeel.proto` if
   real operations take longer.
