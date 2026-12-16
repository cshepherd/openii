# Network boot

The `netboot` branch replaces the cassette routines with a boot over Ethernet
from an **Uthernet II**, or another card with a WIZnet W5100 at the same four
addresses. The firmware asks the local network for a 1024-byte **boot0**, puts
it at $0800 and jumps there. DHCP, ProDOS and VEDRIVE are the boot0's work.

## When it happens

A cold start scans the slots from 7 down to 1, as before. In each slot:

1. a card with the boot signature is started, and the network is not asked;
2. otherwise the slot is asked for a W5100. One that gets a boot0 runs it;
3. otherwise the scan goes on, and ends in BASIC.

So **the card's slot sets its priority**: above the disk controller, the
network is asked first; below it, only when the disk card gives the scan back.
A Disk II card never does (it spins until it finds a disk), so with a Disk II
in slot 6 and the network card in slot 3 the network is never asked.

With a card and no answer, the request goes out 8 times about a second apart
before the scan goes on. Ctrl-Reset during the wait goes to BASIC. A warm
reset asks nothing.

To find the card the firmware writes $80 and then $03 to $C0x4 of each slot
that has no boot ROM, and goes on only if they read back as a W5100's mode
register does. Everything after that also needs the hardware address to read
back.

## Protocol (version 1)

Both datagrams are UDP, from port **6503** to port **6503**.

| | Request | Reply |
|---|---|---|
| From | IP 0.0.0.0, hardware address 02:4F:49:49:00:01 | the server |
| To | 255.255.255.255, FF:FF:FF:FF:FF:FF | **broadcast**: the machine has no IP address yet |
| Contents | the 12 ASCII characters `OPENII-BOOT0`, then the version, $01 | the boot0, **exactly 1024 bytes**, with no header |

- The length is the reply's only check. A datagram of any other length is
  ignored, other machines' requests included.
- The reply must come within about a second. One that comes later is still
  taken, during the next request's wait.
- Every machine waiting takes the same broadcast.
- Every machine has the same hardware address, so a boot0 must set its own
  before it uses DHCP.
- Nothing is authenticated: whoever answers first on the local network
  supplies the code that runs.

## What the boot0 finds

Entered by a jump to **$0800** (its first byte is code, unlike a disk's block
0, whose first byte is a count).

| Where | What |
|---|---|
| X | slot x 16: the card is at $C084,X (mode), $C085,X and $C086,X (address, high and low), $C087,X (data) |
| $07F8 | $Cn, the slot |
| S | $FD after power-on, as a slot ROM finds it |
| $3C-$3F | the server's IP address |
| $40-$41 | its port, high byte first |
| $0800-$0BFF | the boot0 |
| Memory | main RAM, the motherboard ROM at $D000-$FFFF, slot ROMs in, 40-column text, hooks set |

The card is in indirect mode with the address stepping by itself ($03).
Socket 0 is an open UDP socket on port 6503, its destination set to broadcast
port 6503; all sockets have 2 KB each way; the IP address, gateway and mask
are 0. The boot0 may go on with that or reset the chip ($80 to $C084,X).

**Indexed stores.** `STA $C087,X` may read the address before writing it, and
a read of the data port steps the chip's address. The firmware uses bases in
page $BF with X = slot x 16 + $8F, so that the access crosses a page and the
early read goes elsewhere. Self-modified absolute stores also avoid it.

The boot used $00-$01, $2A-$2D and $3C-$43 besides the registers.

## What the cassette's users get

`READ` ($FEFD) and `WRITE` ($FECD) are reported as unsupported entries. `SAVE`,
`LOAD`, `STORE`, `RECALL` and `SHLOAD` in BASIC are `?SYNTAX ERROR`, though
programs holding them load and list; DOS's and ProDOS's own SAVE and LOAD do
not go through them. The Monitor's `W` and `R` ring the bell.

## Testing

`tests/firmware/test_netboot.py` runs the boot against a model of the card in
the simulator (`harness/w5100.py`). MAME 0.284 has no Uthernet II, so there is
no second tier for the network path, and **it has not yet run on real
hardware**.

## Source

`src/reset/netboot.s` (finding the card, asking, waiting), `netsend.s`,
`netsock.s` (chip access, the copy to $0800, tables); called from `SLOTBOOT`
in `src/reset/reset.s`.
