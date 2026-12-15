-- probe_ep_skip.lua -- lever test: force the episode-end state early.
-- Writes 4 to the episode state word 0x80095DD4 at frame SKIP_AT (default 2467,
-- ten frames after the f2457 episode start) and logs the state word plus the
-- display word every frame afterwards, to see whether the game recovers cleanly
-- (battle resumes) or desyncs (hang / garbage display).
--   emu.py ... --script tools/qa/probe_ep_skip.lua --var SKIP_AT=2467 --frames 6000
local ffi = require("ffi")
local mem16 = ffi.cast("uint16_t*", PCSX.getMemPtr())
local function rd16(a) return mem16[math.floor((a - 0x80000000) / 2)] end
local function wr16(a, v) mem16[math.floor((a - 0x80000000) / 2)] = v end
local SKIP_AT = SKIP_AT or 2467
local STATE, DISP = 0x80095DD4, 0x800782F4
local fired = false
L.on_frame(function(f)
  if not fired and f >= SKIP_AT then
    wr16(STATE, 4)
    fired = true
    L.log(string.format("f%d wrote state=4", f))
  end
  if f >= SKIP_AT - 5 then
    L.log(string.format("f%d state=%04X disp=%04X", f, rd16(STATE), rd16(DISP)))
  end
end)