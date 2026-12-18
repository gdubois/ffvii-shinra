-- probe_census.lua - log the clobber-census cave's register snapshots (claim
-- slack, CAVE+88..: exit $at, exit $v0, $v1 entry/exit, $a0 entry/exit) every
-- 50 frames. A register whose exit word differs from its entry word - or from
-- its known entry value ($at/$v0 are 0x80050000, the delay-slot lui) - was
-- clobbered by the VBlank handler while the cave body ran (Session 21).
-- Read-only; main RAM only.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  -- read bytes as Lua numbers: cdata int32 << /* overflows and sign-extends in %X when the top byte >= 0x80.
  return tonumber(mem[o]) + tonumber(mem[o+1]) * 256 + tonumber(mem[o+2]) * 65536 + tonumber(mem[o+3]) * 16777216
end
local BASE = 0x8004A700 + 136
L.on_frame(function(f)
  if f % 50 ~= 0 then return end
  L.log(string.format("CEN f%d at=%08X v0=%08X v1=%08X/%08X a0=%08X/%08X st=%04X clk=%08X",
    f, r32(BASE), r32(BASE + 4), r32(BASE + 8), r32(BASE + 12),
    r32(BASE + 16), r32(BASE + 20),
    r32(0x80095DD4) & 0xFFFF, r32(0x80051568) & 0xFFFFFFFF))
end)
