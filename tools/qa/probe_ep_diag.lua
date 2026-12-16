-- probe_ep_diag.lua: cold-boot timeline diagnostic for the episode probe.
-- The dynarec constraint (a RAM-poked hook never fires; only a baked-in hook does)
-- forces a cold boot, so the proven d3_junon recipe timings (CONFIRM~3568) are void -
-- cold boot reaches the battle much later. This probe pokes NOTHING and just logs the
-- beat-machine state, menu/pause words, cutscene clock, battle mode and the decoded
-- pad word, coarse + on change, so the battle frame, the episode window and the button
-- effects can be located before the gauge-poke trigger + L2+R2 hold are timed.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a) local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local CLK, STATE = 0x80051568, 0x80095DD4          -- dispatcher clock; beat sub-phase (0002 ep, 0004 trans, 0000 idle)
local MENU, PAUSE, MODE, PAD = 0x800F3896, 0x800F7DE8, 0x800F7DAA, 0x80062D78
local lastkey = nil
L.on_frame(L.safe(function(n)
  local c, s = r32(CLK), r16(STATE)
  local m, p, md, pd = r16(MENU), r16(PAUSE), r16(MODE), r16(PAD)
  local key = string.format("%04x/%04x/%04x", s, m, md)
  if n % 120 == 0 or key ~= lastkey then
    L.log(string.format("f%d clk=%08x st=%04x menu=%04x pause=%04x mode=%04x pad=%04x",
      n, c, s, m, p, md, pd))
    lastkey = key
  end
end))
L.log("probe_ep_diag loaded: watching clk/st/menu/pause/mode/pad, no pokes")