-- probe_epend.lua: episode start/end on the command-menu word 0x800F3896
-- (FFFF while closed, ~1 while open; the beat-state and episode-mode words
-- never reset after an episode - findings Session 16 item 1 - so they cannot
-- end-detect). Logs the clock every frame inside each closed-menu window and
-- the window length at reopen.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return tonumber(a) - 0x80000000 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local CLK, MENU = 0x80051568, 0x800F3896
local start = nil
L.on_frame(function(n)
  local m = r32(MENU)
  if m == 0xFFFF then
    if start == nil then
      start = n
      L.log(string.format("E f%d EPISODE START clk=%08X", n, r32(CLK)))
    end
    L.log(string.format("C f%d clk=%08X menu=%04X", n, r32(CLK), m))
  elseif start ~= nil then
    L.log(string.format("E f%d EPISODE END frames=%d clk=%08X", n, n - start, r32(CLK)))
    start = nil
  end
end)