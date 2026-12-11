-- probe_ffwd_nowp3700.lua -- ZERO watchpoints, runs PAST the f2200 stall point toward the episode
-- (~f3568). Same recipe as qa_ffwd_wp_ep (mode=2 Wait, gauge top-ups) minus L.on_write. Decides
-- whether the --debugger stall/crawl past ~f1200 is watchpoint-related or intrinsic to the
-- scenario+debugger. Logs every 100 frames; finishes at 3700.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local MODE = 0x800F7DAA
local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local CONFIRM = 3568
local STOP = 3700
L.on_frame(L.safe(function(n)
  if n >= 100 and n % 300 == 0 then
    mem[off(MODE)] = 2
    mem[off(MODE) + 1] = 0
  end
  if n >= 200 and n < CONFIRM and n % 60 == 0 then
    for i = 0, 2 do
      mem[off(GAUGE[i + 1])] = 0xFF
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
    end
  end
  if n % 100 == 0 then L.log("F " .. n) end
  if n >= STOP then L.finish(0) end
end))
