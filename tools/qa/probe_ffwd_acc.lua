-- probe_ffwd_acc.lua: empirical accumulator-pump test - the ffwd skip's last untested lever.
-- Phase 7 (docs/ffwd-re-findings.md) characterized 0x800D3544/46 as the persistent per-episode
-- display-progress accumulator pair: the BATTLE.X per-frame display builder (0x800D29D4) loads
-- both halfwords at entry ($s7 <- 0x800D3544, $fp <- 0x800D3546), accumulates the record repeat
-- count into $s7 and +2 per record into $fp, and stores the pair at exit (0x800D3274). An
-- exhaustive lui+ori scan found exactly two references module-wide (the prologue load and the
-- epilogue store) and no boot-EXE-side reader, so the static verdict is "output-side counter:
-- pumping desyncs the display without touching the episode duration". That verdict was reasoned,
-- never tested - this run tests it.
--
-- Trigger recipe: identical to probe_ffwd_pump.lua (gauge pokes to 0xFF, MODE=2 Wait, four
-- circles 150 apart; the fourth confirms the limit ~f3568). During the episode window both
-- halfwords get a rate-matched increment every frame (control-run measured: s7 climbs
-- ~1500/frame, fp ~630/frame), doubling the builder's own climb rate. Question: does the
-- episode window move? Does the display corrupt? Does the battle resume cleanly afterward?
-- PUMP=0 is the no-pump control.
-- Vars: PUMP (0/1), PUMP_S7, PUMP_FP, EP_LO, EP_HI, CONFIRM.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function add16(a, d)
  local o = off(a)
  local v = (mem[o] + mem[o + 1] * 256 + d) % 65536
  mem[o] = v % 256
  mem[o + 1] = math.floor(v / 256)
end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local S7, FP = 0x800D3544, 0x800D3546  -- display-builder accumulator pair (halfwords)

local CONFIRM = tonumber(CONFIRM or 3568)
local PUMP = tonumber(PUMP or 0)
local PUMP_S7 = tonumber(PUMP_S7 or 1500)  -- measured natural s7 climb rate (control run)
local PUMP_FP = tonumber(PUMP_FP or 630)   -- measured natural fp climb rate
local EP_LO = tonumber(EP_LO or 3600)
local EP_HI = tonumber(EP_HI or 4900)
local END_AT = tonumber(END_AT or 6600)

local lastmenu, lastpause = nil, nil
local ep_end = nil
local ep_started = false

L.on_frame(L.safe(function(n)
  -- battle-mode re-assert + limit-gauge top-up: the proven trigger recipe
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

  -- the pump: rate-matched increments on both halfwords every frame in the window (doubling
  -- the builder's own climb); stops at episode end so the resumed battle stays clean
  if PUMP == 1 and ep_end == nil and n >= EP_LO and n <= EP_HI then
    add16(S7, PUMP_S7)
    add16(FP, PUMP_FP)
  end

  -- episode-boundary timeline (markers as in probe_ffwd_saw.lua, EPEND misfire fixed)
  local m, p = r16(MENU), r16(PAUSE)
  if lastmenu ~= nil and m ~= lastmenu then
    L.log(string.format("MENU %d %04x -> %04x", n, lastmenu, m))
  end
  if lastpause ~= nil and (p % 2) ~= (lastpause % 2) then
    L.log(string.format("PAUSE %d %04x -> %04x", n, lastpause, p))
  end
  -- the episode is running once the menu leaves 0000 after the confirm; without this the
  -- pre-cutscene 0000 (the menu is closed between the confirm and the cutscene) false-fires
  if n > CONFIRM and m ~= 0x0000 then ep_started = true end
  lastmenu, lastpause = m, p

  -- episode end: first MENU->0000 (battle resumes) after the episode has actually run
  if ep_end == nil and ep_started and m == 0x0000 and lastpause ~= nil then
    ep_end = n
    L.log(string.format("EPEND %d", n))
  end

  -- accumulator trajectory: dense inside the window, sparse outside it
  if (n >= EP_LO - 240 and n <= EP_HI + 240 and n % 8 == 0) or n % 60 == 0 then
    L.log(string.format("A %d s7=%05x fp=%05x menu=%04x pause=%04x", n, r16(S7), r16(FP), m, p))
  end

  -- episode screenshots: every 30 frames across the episode + resume, for visual comparison
  if n >= 3560 and n <= 4880 and n % 30 == 0 then
    L.shot(string.format("ep_f%d.png", n))
  end

  if n == END_AT then
    L.log(string.format("EPEND_TOTAL %s", tostring(ep_end)))
    L.finish(0)
  end
end))