-- probe_ffwd_wp1.lua -- diagnostic: is a SINGLE rare-address write watchpoint cheap?
-- Watches only 0x800782F4 (the episode-specific display-record word; quiet before ~f3568) for
-- 1200 frames. If the run stays near the 155 fps no-watchpoint baseline and hits stay ~0, the
-- 1.3 fps stall in the real cutwriter run was the every-frame 0x8009665C, and a rare-address
-- watchpoint trace is viable. Logs hit count each 100 frames; logs the first hits with pc.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local MODE = 0x800F7DAA
local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local CONFIRM = 3568
local hits = 0
L.on_write(0x800782F4, 0x800782F7, L.safe(function(addr, a2, a3)
  hits = hits + 1
  if hits <= 10 then
    L.log(string.format("WP %d f%d pc=%08X", hits, L.frame, L.pc()))
  end
end))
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
  if n % 100 == 0 then L.log("F " .. n .. " wp=" .. hits) end
  if n >= 1200 then L.finish(0) end
end))
