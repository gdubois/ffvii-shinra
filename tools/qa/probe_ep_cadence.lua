-- probe_ep_cadence.lua -- per-frame dump of the cutscene display/state words inside
-- the episode window, for beat-cadence analysis (JIT rate, no hooks).
--   emu.py ... --script tools/qa/probe_ep_cadence.lua [--var CAD_FROM=2400 --var CAD_TO=3950]
local ffi = require("ffi")
local mem16 = ffi.cast("uint16_t*", PCSX.getMemPtr())
local function rd16(a) return mem16[math.floor((a - 0x80000000) / 2)] end
local FROM = CAD_FROM or 2400
local TO = CAD_TO or 3950
L.on_frame(function(f)
  if f < FROM or f > TO then return end
  L.log(string.format("f%d F4=%04X C0=%04X st=%04X menu=%04X",
    f, rd16(0x800782F4), rd16(0x800783C0), rd16(0x80095DD4), rd16(0x800F3896)))
end)