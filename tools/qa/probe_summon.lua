-- probe_summon.lua: summon-episode window finder.
-- Logs the cutscene clock, beat state (0002 = episode), menu and battle-mode
-- words every 30 frames and on change, so the summon episode's frame window
-- can be located from the log instead of from shots.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a) local o = off(a)
  return mem[o] + mem[o+1] * 256 + mem[o+2] * 65536 + mem[o+3] * 16777216 end
local CLK, ST, MENU, MODE, PAUSE, PAD = 0x80051568, 0x80095DD4, 0x800F3896, 0x800F7DAA, 0x800F7DE8, 0x80062D78
local lastkey = nil
L.on_frame(L.safe(function(n)
  local c, s, m, md = r32(CLK), r16(ST), r16(MENU), r16(MODE)
  local pd = r16(PAD)
  local key = string.format("%04x/%04x/%04x/%04x", s, m, md, pd)
  if n % 30 == 0 or key ~= lastkey then
    L.log(string.format("f%d clk=%08x st=%04x menu=%04x mode=%04x pause=%04x pad=%04x",
      n, c, s, m, md, r16(PAUSE), pd))
    lastkey = key
  end
end))