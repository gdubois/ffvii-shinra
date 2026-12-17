-- probe_epamp.lua: the feature test for the ffwd hook on a restored mid-episode
-- state. Hold L2+R2 (RAW_CHORD 0x0300) from f50 to f1200 and log the episode
-- clock 0x80051568 every 10 frames: retail paces +1/frame (control qa_hookrest),
-- the hook should pace faster while the chord is held. Shots prove the episode
-- still plays instead of freezing.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local CLK = 0x80051568
local held = false
L.on_frame(function(f)
  if f == 50 then
    pad.setOverride(B.L2)
    pad.setOverride(B.R2)
    held = true
  elseif held and f == 1200 then
    pad.clearOverride(B.L2)
    pad.clearOverride(B.R2)
    held = false
  end
  if f <= 1500 and f % 10 == 0 then
    L.log(string.format("W f%d clk=%08X", f, r32(CLK)))
  end
  if f == 300 then L.shot("amp_300") end
  if f == 800 then L.shot("amp_800") end
  if f >= 1500 then L.finish(0) end
end)