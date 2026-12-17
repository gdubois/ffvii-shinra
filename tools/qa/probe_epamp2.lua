-- probe_epamp2.lua: in-run A/B for the ffwd hook on a self-captured mid-episode
-- state. Chord L2+R2 (RAW_CHORD 0x0300) off for f<600, held f600..1399, off
-- after: the clock slope 0x80051568 within ONE run separates hook-inert from
-- hook-amplifying without a second build. Logs the beat word 0x80095DD4, the
-- episode-mode halfword 0x8009C560 and the decoded pad word 0x80062D78 every
-- 10 frames: the v2 cave bails unless the beat word reads 2, but the capture
-- probe caught the episode at 4 - this run shows which values a real episode
-- passes through after restore.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local STATE, EP, CLK, PADW = 0x80095DD4, 0x8009C560, 0x80051568, 0x80062D78
L.on_frame(function(f)
  if f == 600 then
    pad.setOverride(B.L2)
    pad.setOverride(B.R2)
  elseif f == 1400 then
    pad.clearOverride(B.L2)
    pad.clearOverride(B.R2)
  end
  if f <= 2000 and f % 10 == 0 then
    L.log(string.format("A f%d st=%04X ep=%04X pad=%08X clk=%08X",
      f, r16(STATE), r16(EP), r32(PADW), r32(CLK)))
  end
  if f == 300 then L.shot("ab_300") end
  if f == 900 then L.shot("ab_900") end
  if f == 1400 then L.shot("ab_1400") end
  if f >= 2000 then L.finish(0) end
end)