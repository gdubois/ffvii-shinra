-- probe_stview.lua - log the st_check cave's guard-view word (0x8004A77C)
-- every 50 frames so battle / episode / post-episode tested values can be
-- compared. Read-only; main RAM only.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  return mem[o] | (mem[o+1] << 8) | (mem[o+2] << 16) | (mem[o+3] << 24)
end
L.on_frame(function(f)
  if f < 1000 or f % 50 ~= 0 then return end
  L.log(string.format("GV f%d gv=%08X st=%04X", f, r32(0x8004A77C), r32(0x80095DD4) & 0xFFFF))
end)
