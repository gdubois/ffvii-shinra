-- probe_earlyout.lua: empirical test of the cutscene "early-out" lever (the one
-- untested path in docs/ffwd-re-findings.md). The boot-EXE pacing helper at
-- 0x8003d024 waits for the cutscene clock [0x80051568] to reach a beat threshold
-- ($a0); if clock < threshold it spins a countdown, and on exhaustion fires three
-- callbacks (0x80042d48/42ba0/42bb0) before exiting. beqz @0x8003d040 exits when
-- clock >= threshold.
--
-- EA=1 patches 0x8003d03c (slt $v0,$v0,$a0) -> addiu $v0,$zero,0 (0x24020000), so
-- v0=0 and beqz ALWAYS branches to the exit: the helper returns immediately on
-- every call, skipping the wait and the timeout callbacks. If the cutscene then
-- completes faster (and cleanly), the lever works; if it stalls / corrupts / the
-- battle never resolves, the predicted desync is confirmed empirically.
--
-- Verdict inputs (same gauge/menu/pause logic as probe_limitpause.lua):
--   * CONSUMED  : a limit gauge went 0xFF -> 0x00 (the limit really executed)
--   * cutscene clock [0x80051568] trajectory: advances vs stalls during the window
--   * screenshots across the window: animation plays vs freezes vs corrupts
--   * menu/pause/mode: does the battle resume / resolve after the cutscene
-- Vars: EA (0=control, 1=early-out patch), CONFIRM, WINDOW, SHOTLO, SHOTHI.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE, ACTOR = 0x800F3896, 0x800F7DE8, 0x800F7DAA, 0x800F39E0
local PATCH_AT, CLOCK = 0x8003D03C, 0x80051568
local EA = tonumber(EA or 0)
local CONFIRM = tonumber(CONFIRM or 3200)
local WINDOW = tonumber(WINDOW or 1600)
local SHOTLO = tonumber(SHOTLO or 3400)
local SHOTHI = tonumber(SHOTHI or 5400)

local t0, consumed = nil, false
local PATCHED_AT = 10  -- frame to apply the patch (code region loads after frame 1)
local function bars()
  local t = {}
  for i = 0, 2 do
    t[#t + 1] = string.format("%02x/%02x", r8(GAUGE[i + 1]),
      r8(PARTY + i * STRIDE + 0x0F))
  end
  return table.concat(t, " ")
end
L.on_frame(L.safe(function(n)
  if n == 1 then
    mem[off(MODE)] = 2      -- Wait: the mode the pause feature targets
    mem[off(MODE) + 1] = 0
    L.log(string.format("INIT EA=%d patch@%08x=%08x clock=%08x mode=%04x",
      EA, PATCH_AT, r32(PATCH_AT), r32(CLOCK), r16(MODE)))
  end
  if n == PATCHED_AT and EA == 1 then
    -- addiu $v0,$zero,0 : v0=0 -> beqz @0x8003d040 always exits (early-out)
    mem[off(PATCH_AT)] = 0x00
    mem[off(PATCH_AT) + 1] = 0x00
    mem[off(PATCH_AT) + 2] = 0x02
    mem[off(PATCH_AT) + 3] = 0x24
    L.log(string.format("PATCH f%d readback=%08x (expect 24020000)", n, r32(PATCH_AT)))
  end
  if EA == 1 and (n == 100 or n == 1000) then
    L.log(string.format("STICK f%d patch=%08x", n, r32(PATCH_AT)))
  end
  if n >= 200 and n < CONFIRM and n % 60 == 0 then
    for i = 0, 2 do
      mem[off(GAUGE[i + 1])] = 0xFF
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
    end
  end
  if n % 10 == 0 and n >= 300 then
    L.log(string.format("F %d menu=%04x pause=%04x mode=%04x clk=%08x actor=%08x %s",
      n, r16(MENU), r16(PAUSE), r16(MODE), r32(CLOCK), r32(ACTOR), bars()))
  end
  if n == CONFIRM then
    L.log(string.format("READBACK patch@%08x=%08x EA=%d (EA=1 expects 24020000)",
      PATCH_AT, r32(PATCH_AT), EA))
  end
  if n == CONFIRM + 400 then
    for i = 0, 2 do
      if r8(GAUGE[i + 1]) == 0x00 then consumed = true end
    end
    L.log(string.format("CONSUMED %s at %d %s", tostring(consumed), n, bars()))
  end
  if n >= CONFIRM and t0 == nil and r16(MENU) == 0x0000 then t0 = n end
  if SHOTLO > 0 and n >= SHOTLO and n <= SHOTHI and n % 30 == 0 then
    L.shot(string.format("anim_f%d.png", n))
  end
  if t0 and n == t0 + WINDOW then
    L.log(string.format("VERDICT t0=%d consumed=%s clk_end=%08x menu=%04x pause=%04x",
      t0, tostring(consumed), r32(CLOCK), r16(MENU), r16(PAUSE)))
    L.finish(0)
  end
  if t0 == nil and n == CONFIRM + WINDOW then
    L.log("NOANIM menu never closed after CONFIRM - route missed the confirm press")
    L.finish(0)
  end
end))
