"""A WIZnet W5100 on an Uthernet II, as far as the network boot uses it.

Four addresses in the slot's I/O space: $C0x4 the mode register, $C0x5/$C0x6
an address in the chip (high, low), $C0x7 the byte there.  Socket 0 in UDP
mode only.  Written from the owner's hdtelnet, which works on the real card
(docs/sources.md, HDT); everything here is a HYPOTHESIS about the chip until
the firmware has run on one.  MAME 0.284 has no Uthernet II to arbitrate.

Where hdtelnet does not settle a point the model takes the less helpful side,
so firmware that leans on it fails here:
  - the address steps on past the end of a socket's buffer (no wrap);
  - the socket's pointers start anywhere (pointer0), not at 0;
  - SEND, unlike SEND_MAC, sends nothing: it would need ARP to answer;
  - a command that is not OPEN on a closed socket is refused, loudly.
"""

from __future__ import annotations

from dataclasses import dataclass

MODE, ADDR_HI, ADDR_LO, DATA = 4, 5, 6, 7
S0 = 0x0400
OPEN, SEND, SEND_MAC, RECV = 0x01, 0x20, 0x21, 0x40


@dataclass
class Datagram:
    cycle: int
    src_mac: bytes
    src_ip: bytes
    src_port: int
    dst_mac: bytes
    dst_ip: bytes
    dst_port: int
    payload: bytes


class W5100:
    def __init__(self, pointer0: int = 0, on_send=None):
        """on_send(card, datagram) is called for each datagram sent; it may
        deliver() an answer."""
        self.pointer0, self.on_send = pointer0, on_send
        self.sent: list[Datagram] = []
        self.resets = 0
        self.cycle_source = lambda: 0
        self._reset()

    def _reset(self) -> None:
        self.mem = bytearray(0x8000)
        self.mode = self.addr = 0
        self.open = False
        self.rx_rd = self.rx_wr = self.tx_rd = self.pointer0
        for r in (0x24, 0x28):
            self._put16(S0 + r, self.pointer0)

    def _get16(self, a: int) -> int:
        return self.mem[a] << 8 | self.mem[a + 1]

    def _put16(self, a: int, v: int) -> None:
        self.mem[a:a + 2] = (v & 0xFFFF).to_bytes(2, "big")

    # ------------------------------------------------- the slot's addresses
    def read(self, reg: int) -> int | None:
        """None: not one of the card's addresses (the bus floats)."""
        if reg == MODE:
            return self.mode
        if reg == ADDR_HI:
            return self.addr >> 8
        if reg == ADDR_LO:
            return self.addr & 0xFF
        if reg == DATA and self.mode & 1:
            v = self.mem[self.addr & 0x7FFF]
            self._step()
            return v
        return None

    def write(self, reg: int, v: int) -> None:
        if reg == MODE:
            if v & 0x80:
                self.resets += 1
                self._reset()
            else:
                self.mode = v
        elif reg == ADDR_HI:
            self.addr = v << 8 | self.addr & 0xFF
        elif reg == ADDR_LO:
            self.addr = self.addr & 0xFF00 | v
        elif reg == DATA and self.mode & 1:
            a = self.addr & 0x7FFF
            if a == S0 + 1:
                self._command(v)            # reads back 0: taken at once
            else:
                self.mem[a] = v
            self._step()

    def _step(self) -> None:
        if self.mode & 2:
            self.addr = self.addr + 1 & 0xFFFF

    # -------------------------------------------------------------- socket 0
    def _command(self, c: int) -> None:
        m = self.mem
        if c == OPEN:
            if m[S0] != 0x02 or (m[0x1A], m[0x1B]) != (0x55, 0x55):
                raise AssertionError("OPEN: only UDP with 2 KB buffers is modelled")
            self.open, m[S0 + 3] = True, 0x22
            self.port = self._get16(S0 + 4)
        elif not self.open:
            raise AssertionError(f"command ${c:02X} on a closed socket")
        elif c == SEND_MAC:
            wr = self._get16(S0 + 0x24)
            data = bytes(m[0x4000 + (p & 0x7FF)] for p in range(self.tx_rd, self.tx_rd + (wr - self.tx_rd & 0xFFFF)))
            self.tx_rd = wr
            d = Datagram(self.cycle_source(), bytes(m[9:15]), bytes(m[15:19]), self.port,
                         bytes(m[S0 + 6:S0 + 12]), bytes(m[S0 + 12:S0 + 16]), self._get16(S0 + 0x10), data)
            self.sent.append(d)
            if self.on_send:
                self.on_send(self, d)
        elif c == RECV:
            self.rx_rd = self._get16(S0 + 0x28)
            self._received()
        elif c != SEND:
            raise AssertionError(f"command ${c:02X} is not modelled")

    def _received(self) -> None:
        n = self.rx_wr - self.rx_rd & 0xFFFF
        if n > 0x800:
            raise AssertionError("S0_RX_RD moved past what was received")
        self._put16(S0 + 0x26, n)

    def deliver(self, payload: bytes, ip=bytes([192, 168, 1, 9]), port: int = 6503, to_port: int = 6503) -> bool:
        """A broadcast datagram off the wire; False if the chip drops it."""
        data = ip + port.to_bytes(2, "big") + len(payload).to_bytes(2, "big") + payload
        if not self.open or to_port != self.port or (self.rx_wr - self.rx_rd & 0xFFFF) + len(data) > 0x800:
            return False
        for b in data:
            self.mem[0x6000 + (self.rx_wr & 0x7FF)] = b
            self.rx_wr = self.rx_wr + 1 & 0xFFFF
        self._received()
        return True
