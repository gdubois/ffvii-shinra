-- probe_ampdiag.lua: reads the cave's diagnostic words per frame inside the
-- episode window. CNT_ENT+0 (0x8004A778) is the entry counter (counters
-- shape); CNT_ENT+8 (0x8004A780) is the guard's tested value (st_check
-- shape): 0 in-episode when the guard is healthy, garbage when the window is
-- clobbered. The two knobs are mutually exclusive, so one word is dead per
-- build; both are read either way. In-episode, the entry counter must advance
-- with clk and the tested value must read 0 for the amplified path to run.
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
    L.log(string.format("D f%d clk=%08X st=%04X ent=%08X gv=%08X",
      n, r32(CLK), r16(STATE), r32(CNT), r32(CNT + 8)))
  end
end)
