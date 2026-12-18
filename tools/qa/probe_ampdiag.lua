-- probe_ampdiag.lua: reads the st_check cave's diagnostic words per frame.
-- CNT_ENT+0..+16 at 0x8004A778: entries, tested guard value, amplified
-- store value (amp path ran), skip store value (skip path ran). In-episode
-- frames must show exactly one of the two path words advancing with clk.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return tonumber(a) - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local CLK, STATE, CNT = 0x80051568, 0x80095DD4, 0x8004A778
L.on_frame(function(n)
  if r16(STATE) == 2 then
    L.log(string.format("D f%d clk=%08X st=%04X ent=%08X tst=%08X amp=%08X skp=%08X",
      n, r32(CLK), r16(STATE), r32(CNT), r32(CNT + 4), r32(CNT + 8), r32(CNT + 12)))
  end
end)