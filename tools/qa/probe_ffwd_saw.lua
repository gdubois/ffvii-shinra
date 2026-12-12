-- probe_ffwd_saw.lua: empirical pump test for the episode-locked sawtooth beat-duration timer.
-- The trigger recipe is identical to probe_ffwd_clock.lua / probe_ffwd_pump.lua (gauge pokes to
-- 0xFF, MODE=2 Wait, four circles 150 apart; the fourth confirms the limit ~f3568).
--
-- Target: the 0x800F7F04/F1C/F2C/F44 sawtooth timer the monotone countdown sweep bucketed as
-- "mixed" and never pump-tested. Each word pair is a per-beat duration timer: F04.low / F2C.low
-- are "remaining" (count down within a beat), F1C.high / F44.high are "elapsed" (count up), and
-- remaining+elapsed is constant inside a beat (the duration varies per beat - 60/7/30/90/45 units
-- in the reference run, not a uniform 0x3c); on a reset both halves reload (F04's high halfword
-- flips ffff->fbf5->2ed5->...) and a new beat starts. The question this
-- run answers: does driving the countdown faster (so each sequence expires sooner) shorten the
-- episode, or - like the cluster ramps - is the timer parallel to the script-gated critical path?
--
-- The pump is gated, not blind: remaining is only decremented while it is >= DELTA+1, so it never
-- borrows through F04's high halfword and never drives remaining below the reset floor of 1;
-- elapsed gets the matching +DELTA so the 0x3c sum holds by construction. PUMP=0 is the control.
-- Vars: PUMP (0/1), PUMP_DELTA, EP_LO, EP_HI, CONFIRM.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA

-- sawtooth timer words: remaining copies (low half) and elapsed copies (high half)
local REM_I = {idx(0x800F7F04), idx(0x800F7F2C)}
local ELA_I = {idx(0x800F7F1C), idx(0x800F7F44)}

local CONFIRM = tonumber(CONFIRM or 3568)
local PUMP = tonumber(PUMP or 0)
local DELTA = tonumber(PUMP_DELTA or 4)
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

  -- the pump: decrement each remaining copy while it is >= DELTA+1 (no borrow, floor stays 1)
  -- and add the matching DELTA to each elapsed copy so the per-beat remaining+elapsed sum holds.
  if PUMP == 1 and n >= EP_LO and n <= EP_HI then
    for i = 1, 2 do
      local rw = mem32[REM_I[i]]
      if (rw % 65536) >= (DELTA + 1) then
        mem32[REM_I[i]] = rw - DELTA
      end
    end
    for i = 1, 2 do
      local ew = mem32[ELA_I[i]]
      if math.floor(ew / 65536) + DELTA < 65536 then
        mem32[ELA_I[i]] = ew + DELTA * 65536
      end
    end
  end

  -- episode-boundary timeline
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

  -- sawtooth timer progression: remaining (low) of both copies + elapsed (high) of both copies
  if n >= EP_LO - 120 and n <= EP_HI + 120 and n % 8 == 0 then
    local r0 = mem32[REM_I[1]] % 65536
    local r1 = mem32[REM_I[2]] % 65536
    local e0 = math.floor(mem32[ELA_I[1]] / 65536)
    local e1 = math.floor(mem32[ELA_I[2]] / 65536)
    L.log(string.format("S %d menu=%04x pause=%04x rem=%d/%d ela=%d/%d", n, m, p, r0, r1, e0, e1))
  end

  if n == END_AT then
    L.log(string.format("EPEND_TOTAL %s", tostring(ep_end)))
    L.finish(0)
  end
end))