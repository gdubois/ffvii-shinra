-- probe_ffwd_amp_diag.lua: frame-0 diagnostics for the amp injection.
-- Answers two questions the failed amp runs left open: does L.log at n==0 reach log.txt,
-- and what does the d3_junon state's RAM carry at the hook site (0x8003D828 entry word,
-- 0x8003D82C delay slot, first cave bytes at 0x8004B97C)?
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r32(a) return mem32[idx(a)] end
local HOOK, DELAY, CAVE_ADDR = 0x8003D828, 0x8003D82C, 0x8004B97C

local first = true
L.on_frame(L.safe(function(n)
  if first then
    first = false
    L.log(string.format("DIAG n%d hook=%08x delay=%08x cave=%02x%02x%02x%02x",
      n, r32(HOOK), r32(DELAY), mem[off(CAVE_ADDR)], mem[off(CAVE_ADDR) + 1],
      mem[off(CAVE_ADDR) + 2], mem[off(CAVE_ADDR) + 3]))
    L.log("DIAG first-logged")
  end
  if n == 60 then
    L.log(string.format("DIAG n60 hook=%08x", r32(HOOK)))
    L.finish(0)
  end
end))