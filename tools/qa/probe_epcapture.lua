-- probe_epcapture.lua: capture a mid-episode save state from the build under test.
-- Session 6's shape bisect was confounded: a state captured from build X restored
-- onto build Y runs X's code over Y's image, so every shape "hung" identically.
-- Per-build capture kills the confound: run the route on THIS build and save on
-- the first frame the episode word 0x80095DD4 reads 4 (state-in self-consistent).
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
  if f >= 17000 and f <= 26000 and f % 60 == 0 then
    L.log(string.format("W f%d state=%04X mode=%04X clk=%08X", f, r16(STATE), r16(MODE), r32(CLK)))
  end
  -- window top 26000: the hooked build's episode lands ~4000 frames later than
  -- the hook-free build's (f25560 vs f21569 on set A, 2026-12-17)
  if f >= 18000 and f <= 26000 and r16(STATE) == 4 then
    L.log(string.format("EP4 f%d clk=%08X", f, r32(CLK)))
    L.shot("ep4_capture")
    L.save_state("ep_mid.state")
    L.finish(0)
  end
end)