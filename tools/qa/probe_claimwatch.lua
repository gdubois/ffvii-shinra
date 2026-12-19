-- probe_claimwatch.lua: liveness census of the hook claim region
-- 0x8004A700..0x8004A790. On a hook-free build any movement here is game
-- writes (the region is live RAM, not scratch); on a hook build it is the
-- cave's own stores. Every 100 frames, plus a change flag per frame.
local LO, HI = 0x8004A700, 0x8004A790
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return tonumber(a) - 0x80000000 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local prev, changed = {}, false
L.on_frame(function(f)
  if f % 100 ~= 0 then return end
  local diff = {}
  for a = LO, HI - 4, 4 do
    local v = r32(a)
    if prev[a] ~= nil and prev[a] ~= v then changed = true end
    prev[a] = v
    if v ~= 0 then diff[#diff + 1] = string.format("%08X=%08X", a, v) end
  end
  L.log(string.format("CW f%d %s %s", f, changed and "CHG" or "sta",
    table.concat(diff, " ")))
  if f % 1000 ~= 0 then changed = false end
end)