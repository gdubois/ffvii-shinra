-- probe_stview.lua - log the st_check cave's guard-view word (0x8004A780)
-- every 50 frames so battle / episode / post-episode tested values can be
-- compared. Read-only; main RAM only.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  -- read bytes as Lua numbers: cdata int32 << /* overflows and sign-extends in %X when the top byte >= 0x80.
  return tonumber(mem[o]) + tonumber(mem[o+1]) * 256 + tonumber(mem[o+2]) * 65536 + tonumber(mem[o+3]) * 16777216
end
L.on_frame(function(f)
  if f < 1000 or f % 50 ~= 0 then return end
  L.log(string.format("GV f%d gv=%08X st=%04X", f, r32(0x8004A780), r32(0x80095DD4) & 0xFFFF))
end)
