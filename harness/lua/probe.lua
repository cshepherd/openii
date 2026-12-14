-- probe.lua -- OpenII's MAME driver script (autoboot_script).
--
-- Runs a plan of steps written by harness/mame.py (a Lua table in the file
-- named by OPENII_PLAN), one step per frame callback, and writes a line-based
-- result file.  It reports, for the loaded maincpu region, ONLY FNV-1a hashes
-- of 8 KiB windows: the runner matches those against the candidate's halves to
-- prove the candidate is what ran.  No ROM byte ever leaves MAME, so a run
-- that silently loaded a reference ROM cannot leak it into the workspace.

--
-- Device and address-space handles are taken in the FIRST frame callback, not
-- at load: taken at load they are not yet valid, and using one segfaults MAME
-- (0.284) with no message at all.

local plan = dofile(os.getenv("OPENII_PLAN"))
local out = assert(io.open(plan.out, "w"))
local machine, cpu, space, screen
local step = 1
local finished = false

local function fnv32(reg, off, len)
  local h = 0x811C9DC5
  for i = off, off + len - 1 do
    h = ((h ~ reg:read_u8(i)) * 0x01000193) & 0xFFFFFFFF
  end
  return h
end

local function row_base(r)
  return 0x0400 + (r & 7) * 0x80 + (r >> 3) * 0x28
end

local function text_rows()
  local rows = {}
  for r = 0, 23 do
    local b = row_base(r)
    local t = {}
    for c = 0, 39 do t[#t + 1] = string.format("%02X", space:read_u8(b + c)) end
    rows[#rows + 1] = table.concat(t)
  end
  return rows
end

local function decode(code)
  if code >= 0x80 then
    local c = code & 0x7F
    if c < 0x20 then c = c + 0x40 end
    return string.char(c)
  end
  local c = code & 0x3F
  if c < 0x20 then c = c + 0x40 end
  return string.char(c)
end

-- 80-column text: even columns from auxiliary RAM, odd from main, read from
-- the RAM devices' own storage (not the CPU's view, which the soft switches
-- change).  Only the text page, $0400-$07FF: RAM, never a ROM byte.  With no
-- auxiliary card (or a MAME whose item names differ) there are no 80-column
-- rows and the result says so (NOAUX).
local mainram, auxram
local function ram_items()
  if mainram ~= nil then return mainram ~= false end
  mainram, auxram = false, false
  local r, a = machine.devices[":ram"], machine.devices[":aux:ext80"]
  if r and a then
    for k, v in pairs(r.items) do if string.find(k, "m_pointer", 1, true) then mainram = emu.item(v) end end
    if a.items["0/m_ram"] then auxram = emu.item(a.items["0/m_ram"]) end
  end
  if not (mainram and auxram) then mainram, auxram = false, false end
  return mainram ~= false
end

local function cell80(b, c)
  local a = b + (c >> 1)
  assert(a >= 0x0400 and a < 0x0800, "80-column read outside the text page")
  if c & 1 == 0 then return auxram:read(a) end
  return mainram:read(a)
end

local function text_rows80()
  local rows = {}
  if not ram_items() then return rows end
  for r = 0, 23 do
    local b = row_base(r)
    local t = {}
    for c = 0, 79 do t[#t + 1] = string.format("%02X", cell80(b, c)) end
    rows[#rows + 1] = table.concat(t)
  end
  return rows
end

-- wait_text searches the 40-column view and, when there is one, the
-- 80-column view: it cannot tell which mode the screen is in without
-- reading a soft switch, and a status read is still an I/O access.
local function screen_text()
  local lines = {}
  for r = 0, 23 do
    local b = row_base(r)
    local t = {}
    for c = 0, 39 do t[#t + 1] = decode(space:read_u8(b + c)) end
    lines[#lines + 1] = table.concat(t)
  end
  if ram_items() then
    for r = 0, 23 do
      local b = row_base(r)
      local t = {}
      for c = 0, 79 do t[#t + 1] = decode(cell80(b, c)) end
      lines[#lines + 1] = table.concat(t)
    end
  end
  return table.concat(lines, "\n")
end

-- record_entries (spec 9, instrumentation): every transfer of control from
-- RAM into the candidate ROM, by target and caller.  A read is an
-- instruction fetch when its address is the CPU's PC (measured: operand
-- and dummy reads carry the instruction's own PC).  Whether $C100-$FFFF is
-- the candidate ROM at that moment (and not language-card RAM or a card's
-- ROM) is decided here by comparing the fetched byte with the candidate
-- region's: only that verdict leaves MAME, never a byte.  A language-card
-- copy of the candidate's own code would count as ROM.  The caller's opcode
-- (RAM) gives the kind; nothing else about the caller is read.
-- call_via (optional): the candidate's address of BASIC's JMP to a CALL's
-- address (CALLJ).  That transfer leaves from the ROM, so the rule above
-- misses it; a candidate-ROM fetch straight after a fetch at call_via is
-- recorded as kind "basic", caller $0000 (the caller is a BASIC line).
local entries, nentries = {}, 0
local MAX_ENTRIES = 4000
local KIND = {[0x20] = "call", [0x4C] = "jump", [0x6C] = "jump", [0x7C] = "jump",
              [0x60] = "return", [0x40] = "return", [0x00] = "brk"}
local function record_entry(key, kind)
  local e = entries[key]
  if e then
    e.n = e.n + 1
  elseif nentries < MAX_ENTRIES then
    nentries = nentries + 1
    entries[key] = {n = 1, kind = kind, frame = screen:frame_number()}
  end
end
local function start_entries(call_via)
  if openii_entry_tap then return end
  local reg = machine.memory.regions[":maincpu"]
  local last_op, last_code = 0xFFFF, 0   -- recording starts with no RAM caller
  local after_call = false
  local state_pc = cpu.state["PC"]
  openii_entry_tap = space:install_read_tap(0x0000, 0xFFFF, "openii_entries", function(off, data, mask)
    if off ~= state_pc.value then return data end
    local was_call = after_call
    after_call = (call_via ~= nil and off == call_via)
    if off < 0xC000 then
      last_op, last_code = off, data & 0xFF
    elseif off >= 0xC100 then
      -- $D000 and up with the language card's RAM read ($C012 bit 7, a
      -- status read with no side effect) is RAM, whatever its bytes
      -- (basic.corpus.027 answer 2: titles run their own code there).
      local candidate = reg and reg:read_u8(off - 0xC000) == (data & 0xFF)
        and not (off >= 0xD000 and space:read_u8(0xC012) & 0x80 ~= 0)
      if was_call and candidate then
        record_entry(off * 65536, "basic")
      elseif last_op < 0xC000 and candidate then
        local key = off * 65536 + last_op
        record_entry(key, KIND[last_code] or "other")
      end
      last_op = 0xFFFF   -- now in ROM (or a card's): not RAM
    end
    return data
  end)
end

-- record_rom_reads (instrumentation): data reads of the candidate ROM made
-- by code running in RAM, by reading instruction and address (not the
-- CPU's own reads for RTS, RTI and BRK, measured in the harness test).  A read is
-- data when its address is not the CPU's PC; the PC then is the reading
-- instruction's own (as for record_entries).  As there, whether the address
-- holds the candidate ROM at that moment is decided by comparing the byte
-- read with the candidate region's: only addresses and counts leave MAME,
-- never a byte.
local romreads, nromreads = {}, 0
local MAX_ROMREADS = 4000
local function start_rom_reads()
  if openii_romread_tap then return end
  local reg = machine.memory.regions[":maincpu"]
  local state_pc = cpu.state["PC"]
  openii_romread_tap = space:install_read_tap(0xC100, 0xFFFF, "openii_romreads", function(off, data, mask)
    local pc = state_pc.value
    if off == pc or pc >= 0xC000 then return data end
    -- The CPU's own reads: RTS and RTI read the byte below the address they
    -- pull, BRK reads its vector.  The opcode is RAM (pc < $C000).
    local op = space:read_u8(pc)
    if op == 0x60 or op == 0x40 or op == 0x00 then return data end
    if reg and reg:read_u8(off - 0xC000) == (data & 0xFF) then
      local key = pc * 65536 + off
      local e = romreads[key]
      if e then
        e.n = e.n + 1
      elseif nromreads < MAX_ROMREADS then
        nromreads = nromreads + 1
        romreads[key] = {n = 1, frame = screen:frame_number()}
      end
    end
    return data
  end)
end

local function write_rom_reads()
  if not openii_romread_tap then return end
  for key, e in pairs(romreads) do
    out:write(string.format("ROMREAD %04X %04X %d %d\n", key // 65536, key % 65536, e.n, e.frame))
  end
  if nromreads >= MAX_ROMREADS then out:write("ROMREADS_FULL\n") end
end

-- record_screen_writes (instrumentation): writes to the text pages
-- ($0400-$07FF, main or auxiliary as the switches select), by writer PC and
-- value written: {n, frame, first address}.  The PC is the CPU's at the
-- write, within the writing instruction (the harness test measures where).
-- Values are RAM contents, as a screen snapshot's are.
local scrwrites, nscrwrites = {}, 0
local MAX_SCRWRITES = 4000
local function start_screen_writes()
  if openii_scrwrite_tap then return end
  local state_pc = cpu.state["PC"]
  openii_scrwrite_tap = space:install_write_tap(0x0400, 0x07FF, "openii_scrwrites", function(off, data, mask)
    local key = state_pc.value * 256 + (data & 0xFF)
    local e = scrwrites[key]
    if e then
      e.n = e.n + 1
    elseif nscrwrites < MAX_SCRWRITES then
      nscrwrites = nscrwrites + 1
      scrwrites[key] = {n = 1, frame = screen:frame_number(), addr = off}
    end
    return data
  end)
end

local function write_screen_writes()
  if not openii_scrwrite_tap then return end
  for key, e in pairs(scrwrites) do
    out:write(string.format("SCRWRITE %04X %02X %d %d %04X\n", key // 256, key % 256, e.n, e.frame, e.addr))
  end
  if nscrwrites >= MAX_SCRWRITES then out:write("SCRWRITES_FULL\n") end
end

local function write_entries()
  if not openii_entry_tap then return end
  for key, e in pairs(entries) do
    out:write(string.format("ENTRY %04X %04X %s %d %d\n", key // 65536, key % 65536, e.kind, e.n, e.frame))
  end
  if nentries >= MAX_ENTRIES then out:write("ENTRIES_FULL\n") end
end

-- The display switches, from the IIe's status reads: bit 7 of $C01A TEXT,
-- $C01B MIXED, $C01C PAGE2, $C01D HIRES, $C01E ALTCHAR, $C01F 80COL.  Only
-- these: $C010 would clear the keyboard strobe.  Bits 0-6 are the floating
-- bus and are dropped.
local function mode_bits()
  local t = {}
  for a = 0xC01A, 0xC01F do
    assert(a >= 0xC01A and a <= 0xC01F, "status read outside $C01A-$C01F")
    t[#t + 1] = string.format("%02X", space:read_u8(a) & 0x80)
  end
  return table.concat(t, " ")
end

local function snap(label)
  out:write("SNAP " .. label .. "\n")
  for _, row in ipairs(text_rows()) do out:write("ROW " .. row .. "\n") end
  out:write("MODE " .. mode_bits() .. "\n")
  local rows80 = text_rows80()
  if #rows80 == 0 then out:write("NOAUX\n") end
  for _, row in ipairs(rows80) do out:write("ROW80 " .. row .. "\n") end
end

local function finish(status)
  if finished then return end
  finished = true
  local reg = machine.memory.regions[":maincpu"]
  if reg then
    for off = 0, reg.size - 0x2000, 0x2000 do
      out:write(string.format("REGION %d %08X\n", off, fnv32(reg, off, 0x2000)))
    end
  else
    out:write("NOREGION\n")
  end
  write_entries()
  write_rom_reads()
  write_screen_writes()
  out:write(string.format("PC %04X\n", cpu.state["PC"].value))
  out:write(string.format("FRAME %d\n", screen:frame_number()))
  out:write("STATUS " .. status .. "\n")
  out:close()
  machine:exit()
end

-- The subscription is held in a GLOBAL.  If nothing references it, Lua's
-- collector frees it and the callback stops (or MAME crashes): small scripts
-- never collect before they finish, so this only bites once a probe does real
-- work.  The deprecated register_frame_done has the same hazard, unhidden.
openii_probe_sub = emu.add_machine_frame_notifier(function()
  if finished then return end
  if not machine then
    machine = manager.machine
    cpu = machine.devices[":maincpu"]
    space = cpu.spaces["program"]
    screen = machine.screens[":screen"]
  end
  local f = screen:frame_number()
  if f >= plan.max_frames then
    out:write("TIMEOUT max_frames\n")
    snap("timeout")
    finish("TIMEOUT")
    return
  end
  local s = plan.steps[step]
  if s == nil then
    finish("DONE")
    return
  end
  if s.op == "wait_frames" then
    s.until_frame = s.until_frame or (f + s.n)
    if f >= s.until_frame then step = step + 1 end
  elseif s.op == "wait_text" then
    s.deadline = s.deadline or (f + s.timeout)
    if string.find(screen_text(), s.text, 1, true) then
      out:write(string.format("WAITED %d %d\n", step, f))
      step = step + 1
    elseif f >= s.deadline then
      out:write("TIMEOUT wait_text " .. step .. "\n")
      snap("timeout")
      finish("TIMEOUT")
    end
  elseif s.op == "type" then
    machine.natkeyboard.in_use = true
    machine.natkeyboard:post(s.text)
    step = step + 1
  elseif s.op == "peek" then
    -- RAM only: the plan builder refuses $C000 and up, and so does this, so a
    -- peek can never carry ROM bytes (of any ROM) out of the emulator.
    if s.addr < 0 or s.len < 1 or s.addr + s.len > 0xC000 then
      out:write("BADSTEP peek outside RAM\n")
      finish("ERROR")
      return
    end
    local t = {}
    for i = 0, s.len - 1 do t[#t + 1] = string.format("%02X", space:read_u8(s.addr + i)) end
    out:write("PEEK " .. s.label .. " " .. table.concat(t) .. "\n")
    step = step + 1
  elseif s.op == "record_rom_reads" then
    start_rom_reads()
    step = step + 1
  elseif s.op == "record_screen_writes" then
    start_screen_writes()
    step = step + 1
  elseif s.op == "record_entries" then
    start_entries(s.call_via)
    step = step + 1
  elseif s.op == "snapshot" then
    snap(s.label)
    step = step + 1
  else
    out:write("BADSTEP " .. tostring(s.op) .. "\n")
    finish("ERROR")
  end
end)
