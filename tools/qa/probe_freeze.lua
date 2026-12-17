-- probe_freeze.lua: frame-exact trace around the verdict-route freeze point.
-- verdict2 (hook + state-in + recipe route) hard-hangs at f2440 with the clock
-- word pinned; the control arm on the identical route runs clean. This probe
-- logs every frame in 2360..2560 - clock, beat state, hook word, the four cave
-- words (clobber check), pad word, menu and pause words - so the freeze frame
-- and any last-write-before-freeze are visible in one run.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t", PCSX.getMemPtr())
local function rd32(a) return ffi.cast("uint32_t*", mem + (a - 0x80000000))[0] end
local function rd16(a) return ffi.cast("uint16_t*", mem + (a - 0x80000000))[0] end
local CLOCK, STATE, HOOK, CAVE, PAD = 0x80051568, 0x80095DD4, 0x8003D854, 0x80062390, 0x80062D78
local MENU, PAUSE = 0x800F3896, 0x800F7DE8
L.on_frame(L.safe(function(n)
  if n >= 2360 and n <= 2560 then
    L.log(string.format(
      "FZ %d clk=%08x st=%08x hook=%08x c0=%08x c1=%08x c2=%08x c3=%08x pad=%04x menu=%04x pause=%04x",
      n, rd32(CLOCK), rd32(STATE), rd32(HOOK),
      rd32(CAVE), rd32(CAVE + 4), rd32(CAVE + 8), rd32(CAVE + 12),
      rd16(PAD), rd16(MENU), rd16(PAUSE)))
  elseif n % 20 == 0 then
    L.log(string.format("FZs %d clk=%08x st=%08x hook=%08x", n, rd32(CLOCK), rd32(STATE), rd32(HOOK)))
  end
end))