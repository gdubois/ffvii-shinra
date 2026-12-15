-- probe_chordclean.lua: clean-boot chord QA for the shipped ffwd skip hook.
-- The hook is part of the disc image (qa_hookproof0/1: gate word 08012e5f at
-- 0x8003D854 on a clean boot), so the JIT compiles the hooked code from the
-- first dispatcher execution - no --state-in (stale pre-hook code) and no RAM
-- injection (the JIT has already cached the retail block by injection time).
-- Recipe: qa_limitrun5 four-circle minus Start (route_ffwd_clock.txt) + gauge
-- top-up + mode=2 re-assert, per probe_ffwd_capture.lua. CHORD=1 holds L2+R2
-- (the battle-unused skip chord) across the episode window.
-- Vars: CHORD (0/1), CONFIRM (fourth-circle frame).
local ffi = require("ffi")
local STATE, CLK, PADW = 0x80095DD4, 0x80051568, 0x80062D78
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local function rd(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + (a - 0x80000000))[0] end
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MODE = 0x800F7DAA
local CONFIRM = tonumber(CONFIRM or 3568)

local held, t0, epstart = false, 0, 0

L.on_frame(L.safe(function(f)
  if f >= 100 and f % 300 == 0 then
    mem[off(MODE)] = 2
    mem[off(MODE) + 1] = 0
  end
  if f >= 200 and f < CONFIRM and f % 60 == 0 then
    for i = 0, 2 do
      mem[off(GAUGE[i + 1])] = 0xFF
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
    end
  end
  local st = rd(STATE) & 0xFFFF
  if f % 100 == 0 then
    L.log(string.format("f%d state=%04x clk=%08x gate=%08x padw=%04x",
      f, st, rd(CLK), rd(0x8003D854), rd(PADW)))
  end
  if st == 2 and epstart == 0 then
    epstart = f
    L.log(string.format("EP_START f%d", f))
  elseif epstart > 0 and st ~= 2 then
    L.log(string.format("EP_END f%d (state=%04x) clk=%08x", f, st, rd(CLK)))
    if held then pad.clearOverride(B.L2); pad.clearOverride(B.R2); held = false end
  end
  if epstart > 0 and CHORD ~= 0 and st == 2 and f - epstart <= 1100 then
    if not held then
      pad.setOverride(B.L2); pad.setOverride(B.R2); held = true
      L.log(string.format("CHORD_ON f%d padw=%04x", f, rd(PADW)))
    end
  end
  if f > 5200 then L.log("STOP f5200"); L.finish(0) end
end))