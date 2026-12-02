#!/usr/bin/env python3
"""Minimal TCP simulator for the Azenta Automated Plate Seal Remover (XPeel).

Emulates the RS-232 command protocol as seen through a terminal server, so the
EPICS IOC can be tested without hardware:

    python3 tools/xpeel_sim.py --port 4001 [--peel-time 5]

then start the IOC with XPEEL_HOST=127.0.0.1:4001.

Protocol (per the AD-SDL brooks_xpeel_module driver, checked against a real
unit with firmware 2.11 behind a telnet-mode terminal server):
    *<cmd>[:<args>]\\r\\n  ->  [*ack], [*data], *ready:EE,EE,EE

By default the simulator mimics that real unit: telnet option negotiation on
connect, "\\r\\0\\n" line endings, and a blank tape count (" *tape:,").
Use --raw for a plain TCP port and --tape-count to report tape numbers.

Simulator-only commands, handy for testing alarms:
    *simerr:NN   set the error code reported in the first *ready slot
    *simseal     put a sealed plate back on the nest
    *simmute:1   stop replying to commands (*simmute:0 to resume)
"""

import argparse
import socket
import socketserver
import threading
import time


class State:
    def __init__(self, peel_time: float):
        self.lock = threading.Lock()
        self.peel_time = peel_time
        self.supply = 25  # units of 10 de-seals
        self.takeup = 30
        self.threshold = 400
        self.platecheck = True
        self.seal_on_plate = True
        self.errors = [0, 0, 0]
        self.muted = False
        self.telnet = True
        self.tape_count = False

    def clear_latched(self) -> None:
        """Illegal-command errors clear once they have been reported."""
        self.errors = [0 if e == 5 else e for e in self.errors]

    def ready(self) -> str:
        line = "*ready:" + ",".join(f"{e:02d}" for e in self.errors)
        self.clear_latched()
        return line


class Handler(socketserver.StreamRequestHandler):
    state: State

    # Telnet: IAC WILL ECHO, IAC WILL SGA, IAC WILL BINARY, IAC DO BINARY
    TELNET_HELLO = b"\xff\xfb\x01\xff\xfb\x03\xff\xfb\x00\xff\xfd\x00"

    def send(self, line: str) -> None:
        print(f"  -> {line!r}")
        eol = b"\r\0\n" if self.state.telnet else b"\r\n"
        self.wfile.write(line.encode() + eol)
        self.wfile.flush()

    @staticmethod
    def strip_telnet(data: bytes) -> bytes:
        """Remove telnet IAC sequences a client may send back."""
        out, i = bytearray(), 0
        while i < len(data):
            b = data[i]
            if b != 0xFF:
                out.append(b); i += 1
            elif i + 1 < len(data) and data[i + 1] == 0xFF:
                out.append(0xFF); i += 2
            elif i + 1 < len(data) and data[i + 1] == 0xFA:  # subnegotiation
                end = data.find(b"\xff\xf0", i)
                i = len(data) if end < 0 else end + 2
            elif i + 1 < len(data) and data[i + 1] in (0xFB, 0xFC, 0xFD, 0xFE):
                i += 3
            else:
                i += 2
        return bytes(out)

    def handle(self) -> None:
        print(f"connection from {self.client_address}")
        if self.state.telnet:
            self.wfile.write(self.TELNET_HELLO)
            self.wfile.flush()
        for raw in self.rfile:
            line = self.strip_telnet(raw).replace(b"\0", b"").decode(errors="replace").strip()
            if not line:
                continue
            print(f"<-  {line}")
            with self.state.lock:
                if self.state.muted and not line.startswith("*simmute"):
                    continue
                self.dispatch(line)
        print("connection closed")

    def dispatch(self, line: str) -> None:
        s = self.state
        if not line.startswith("*"):
            s.errors[0] = 5
            self.send(s.ready())
            return
        cmd, _, arg = line[1:].partition(":")

        if cmd == "stat":
            self.send(s.ready())
        elif cmd == "version":
            self.send("*2.11")
            self.send(s.ready())
        elif cmd == "tapeleft":
            self.send("*ack")
            # The real unit sends a leading space, and blank counts when the
            # tape counter isn't set up.
            if s.tape_count:
                self.send(f" *tape:{s.supply},{s.takeup}")
            else:
                self.send(" *tape:,")
            self.send(s.ready())
        elif cmd in ("reset", "movein", "moveout", "moveup", "movedown", "movespool"):
            self.send("*ack")
            time.sleep(1.0)
            s.errors = [0, 0, 0] if cmd == "reset" else s.errors
            self.send(s.ready())
        elif cmd == "restart":
            self.send("*ack")
            s.errors = [0, 0, 0]
        elif cmd == "xpeel":
            if len(arg) != 2 or arg[0] not in "123456789" or arg[1] not in "1234":
                self.send("*ack")
                s.errors[0] = 5
                self.send(s.ready())
                return
            self.send("*ack")
            time.sleep(s.peel_time)
            s.seal_on_plate = False
            s.supply = max(0, s.supply - 1)
            s.takeup = max(0, s.takeup - 1)
            s.errors = [0, 0, 0]
            if s.supply < 3:
                s.errors[1] = 20
            self.send(s.ready())
        elif cmd == "sealcheck":
            self.send("*ack")
            time.sleep(0.5)
            first = 4 if s.seal_on_plate else 0
            self.send(f"*ready:{first:02d},{s.errors[1]:02d},{s.errors[2]:02d}")
        elif cmd == "platecheck":
            s.platecheck = arg == "y"
            self.send("*ack")
            self.send(s.ready())
        elif cmd == "sealstat":
            self.send("*ack")
            self.send(f"*seal:{s.threshold:03d}")
            self.send(s.ready())
        elif cmd in ("sealhigher", "seallower"):
            s.threshold = int(arg)
            self.send("*ack")
            self.send(f"*seal:{s.threshold:03d}")
            self.send(s.ready())
        elif cmd == "simerr":
            s.errors[0] = int(arg)
            self.send(s.ready())
        elif cmd == "simseal":  # put a sealed plate back on
            s.seal_on_plate = True
            self.send(s.ready())
        elif cmd == "simmute":  # *simmute:1 = stop replying (device powered off)
            s.muted = arg == "1"
        else:
            s.errors[0] = 5
            self.send(s.ready())


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=4001)
    ap.add_argument("--peel-time", type=float, default=5.0, help="seconds per peel")
    ap.add_argument("--raw", action="store_true", help="plain TCP, no telnet framing")
    ap.add_argument("--tape-count", action="store_true", help="report numeric tape counts")
    args = ap.parse_args()

    Handler.state = State(args.peel_time)
    Handler.state.telnet = not args.raw
    Handler.state.tape_count = args.tape_count
    with Server((args.host, args.port), Handler) as srv:
        print(f"XPeel simulator listening on {args.host}:{args.port}")
        srv.serve_forever()


if __name__ == "__main__":
    main()
