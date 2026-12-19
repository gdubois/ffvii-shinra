-- probe_menu.lua: map the battle command-menu row word.
-- Logs a window of words around the command-menu state word (0x800F3890+) on
-- change, so route taps (up/down/circle) can be tied to row indices.
-- Files go through the driver's L.write_file (Support.File), not io.open.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  return tonumber(mem[o]) + tonumber(mem[o+1]) * 256
       + tonumber(mem[o+2]) * 65536 + tonumber(mem[o+3]) * 16777216
end
local BASE, COUNT = 0x800F3800, 96
local last, lines, f = {}, {}, 0
L.on_frame(function()
  f = f + 1
  if f % 60 == 0 then L.log("probe alive f" .. f) end
  if f < 20 then return end
  local changed = false
  for i = 0, COUNT - 1 do
    local v = r32(BASE + i * 4)
    if last[i] ~= v then changed = true end
    last[i] = v
  end
  if not changed and f % 15 ~= 0 then return end
  local parts = {}
  for i = 0, COUNT - 1 do parts[#parts + 1] = string.format("%08X", last[i]) end
  lines[#lines + 1] = string.format("f%d %s", f, table.concat(parts, " "))
  if f >= 250 then
    L.write_file("menu_probe.txt", table.concat(lines, "\n") .. "\n")
    f = -100000
  end
end)