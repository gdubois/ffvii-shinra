-- probe_epwatch.lua: post-restore watch for the self-restore bisect. After a
-- state-in the frame counter restarts at 0: log episode word, mode and clock
-- every 10 frames for 1500 frames. A hang shows as a silent log killed by the
-- driver timeout; clean progression shows clk advancing and state leaving 4.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local STATE, CLK, MODE = 0x80095DD4, 0x80051568, 0x800F7DAA
L.on_frame(function(f)
  if f <= 1500 and f % 10 == 0 then
    L.log(string.format("W f%d state=%04X mode=%04X clk=%08X", f, r16(STATE), r16(MODE), r32(CLK)))
  end
  if f == 500 then L.shot("post_restore_500") end
  if f == 1000 then L.shot("post_restore_1000") end
  if f >= 1500 then L.finish(0) end
end)