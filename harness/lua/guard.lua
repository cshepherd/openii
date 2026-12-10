-- guard.lua -- OpenII's autoboot script for interactive MAME sessions
-- (tools/play.py).
--
-- The session must run the candidate and nothing else.  At machine start,
-- before the first frame is shown, this hashes the loaded maincpu region in
-- 8 KiB windows (FNV-1a) and compares them with the candidate's two halves
-- (OPENII_EXPECT: "CCCCCCCC,DDDDDDDD").  If either half is missing, MAME
-- exits.  As with probe.lua, only the verdict leaves MAME: no ROM byte,
-- no hash of a reference ROM.
--
-- OPENII_GUARD_OUT names a file for the verdict ("CANDIDATE" or "REFUSED");
-- OPENII_CHECK_ONLY=1 exits right after the check (the self-test).

local want, need = {}, 0
for h in string.gmatch(os.getenv("OPENII_EXPECT") or "", "%x+") do
  want[tonumber(h, 16)] = true
  need = need + 1
end
local out_path = os.getenv("OPENII_GUARD_OUT")
local check_only = os.getenv("OPENII_CHECK_ONLY") == "1"
local checked = false

local function fnv32(reg, off, len)
  local h = 0x811C9DC5
  for i = off, off + len - 1 do
    h = ((h ~ reg:read_u8(i)) * 0x01000193) & 0xFFFFFFFF
  end
  return h
end

local function report(verdict)
  if out_path then
    local f = assert(io.open(out_path, "w"))
    f:write(verdict .. "\n")
    f:close()
  end
  print("openii guard: " .. verdict)
end

local function check()
  if checked then return end
  checked = true
  local machine = manager.machine
  local reg = machine.memory.regions[":maincpu"]
  local found, n = {}, 0
  if reg then
    for off = 0, reg.size - 0x2000, 0x2000 do
      local h = fnv32(reg, off, 0x2000)
      if want[h] and not found[h] then
        found[h] = true
        n = n + 1
      end
    end
  end
  if need == 0 or n < need then
    report("REFUSED: the loaded ROM region does not contain the candidate")
    machine:exit()
  elseif check_only then
    report("CANDIDATE")
    machine:exit()
  else
    report("CANDIDATE")
  end
end

-- Held in globals: an unreferenced subscription is collected and stops.
openii_guard_reset = emu.add_machine_reset_notifier(check)
openii_guard_frame = emu.add_machine_frame_notifier(check)
