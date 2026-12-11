-- probe_ffwd_wp_ep.lua -- episode hit-rate + per-hit cost + first writer PCs for 0x800782F4.
-- The findings' array base (9-word sprite-record array 0x800782F4-0x80078388, reset at episode
-- start ~f3568). Pre-episode it is quiet (wp1 diagnostic: 0 hits / 1200 frames at 138 fps).
-- This runs INTO the episode (STOP=4000) to measure: (a) hits per 100 episode frames, (b) whether
-- the episode segment crawls (per-hit pause/resume cost), (c) the first writer PCs. The fatal
-- every-frame 0x8009665C is deliberately NOT watched. Same recipe as qa_ffwd_clock.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local MODE = 0x800F7DAA
local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local CONFIRM = 3568
local STOP = 4000
local hits = 0
L.on_write(0x800782F4, 0x800782F7, L.safe(function(addr, a2, a3)
  hits = hits + 1
  if hits <= 30 then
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
  if n >= STOP then L.finish(0) end
end))
