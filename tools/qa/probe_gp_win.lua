-- probe_gp_win.lua -- per-frame change sampling of the EXE gp-relative struct window
-- (gp = 0x80062D44; phase handlers touch gp+0x94/+0x214/+0x254/+0x2A8).
-- Logs only words that changed since the previous frame: finds the episode-progression
-- words (beat counter / sub-phase) at JIT rate without hooks.
--   emu.py ... --script tools/qa/probe_gp_win.lua --var GP_FROM=2400 --var GP_TO=3900
local ffi = require("ffi")
local mem16 = ffi.cast("uint16_t*", PCSX.getMemPtr())
local function rd16(a) return mem16[math.floor((a - 0x80000000) / 2)] end
local FROM = GP_FROM or 2400
local TO = GP_TO or 3900
local LO, HI = 0x80062DD0, 0x80063010
local prev = {}
for a = LO, HI - 2, 2 do prev[a] = rd16(a) end
L.on_frame(function(f)
  if f < FROM then return end
  if f > TO then return end
  local parts = {}
  for a = LO, HI - 2, 2 do
    local v = rd16(a)
    if v ~= prev[a] then
      parts[#parts + 1] = string.format("%04X:%04X", a, v)
      prev[a] = v
    end
  end
  if #parts > 0 then L.log(string.format("f%d %s", f, table.concat(parts, " "))) end
end)