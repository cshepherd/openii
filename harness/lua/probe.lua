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

local function snap(label)
  out:write("SNAP " .. label .. "\n")
  for _, row in ipairs(text_rows()) do out:write("ROW " .. row .. "\n") end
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
  elseif s.op == "snapshot" then
    snap(s.label)
    step = step + 1
  else
    out:write("BADSTEP " .. tostring(s.op) .. "\n")
    finish("ERROR")
  end
end)
