-- probe_ffwd_clockamp.lua: clock-amplification test - the one ffwd lever never cleanly tested.
-- The beat dispatcher's clock store (boot EXE 0x8003D854: sw clock+1 -> 0x80051568) advances the
-- scene clock +1/frame (control trajectory measured in qa_waitpump: clk=+10/10f). The beat-end
-- gate reads that clock (sprite-sequencer analysis: "beat end is gated by the clock, not the
-- counter"), so racing the clock K/frame should end beats K+1x faster and shorten the episode.
-- ffwd_amp tested DISPATCHER RE-ENTRY (body x4) and was pulled on a mechanism argument that
-- conflated re-entry with clock racing; its empirical arms were void (recipe stalled in all arms
-- incl. ctrl). This probe races ONLY the clock word - no re-entry - with the proven four-circle
-- trigger (probe_ffwd_acc recipe) and logs the clock trajectory so a landed poke is provable:
-- control slope +1/frame vs experiment slope +(1+K)/frame.
-- CLOCKAMP=K adds K to the word every frame while the episode runs, stopping at EPEND so the
-- resumed battle stays clean. CLOCKAMP=0 is the no-pump control.
-- Question: does the episode window shorten? Does the sub-phase cycle (0x80095DD4) accelerate?
-- Does the battle resume cleanly afterward?
-- Vars: CLOCKAMP (K), EP_LO, EP_HI, CONFIRM, END_AT.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function add32(a, d)
  local o = off(a)
  local v = (r32(a) + d) % 4294967296
  mem[o] = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216) % 256
end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local CLK, STATE = 0x80051568, 0x80095DD4  -- dispatcher clock word; beat-machine sub-phase word

local CONFIRM = tonumber(CONFIRM or 3568)
local CLOCKAMP = tonumber(CLOCKAMP or 0)
local EP_LO = tonumber(EP_LO or 3600)
local EP_HI = tonumber(EP_HI or 4900)
local END_AT = tonumber(END_AT or 6500)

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

  -- the pump: race the dispatcher's clock word while the episode runs
  if CLOCKAMP > 0 and ep_started and ep_end == nil and n >= EP_LO and n <= EP_HI then
    add32(CLK, CLOCKAMP)
  end

  -- episode-boundary timeline (markers as in probe_ffwd_acc.lua)
  local m, p = r16(MENU), r16(PAUSE)
  if lastmenu ~= nil and m ~= lastmenu then
    L.log(string.format("MENU %d %04x -> %04x", n, lastmenu, m))
  end
  if lastpause ~= nil and (p % 2) ~= (lastpause % 2) then
    L.log(string.format("PAUSE %d %04x -> %04x", n, lastpause, p))
  end
  -- the episode is running once the menu leaves 0000 after the confirm
  if n > CONFIRM and m ~= 0x0000 then ep_started = true end
  lastmenu, lastpause = m, p

  -- episode end: first MENU->0000 (battle resumes) after the episode has actually run
  if ep_end == nil and ep_started and m == 0x0000 and lastpause ~= nil then
    ep_end = n
    L.log(string.format("EPEND %d", n))
  end

  -- clock + sub-phase trajectory: dense inside the window, sparse outside it
  if (n >= EP_LO - 240 and n <= EP_HI + 240 and n % 8 == 0) or n % 60 == 0 then
    L.log(string.format("C %d clk=%08x state=%04x menu=%04x pause=%04x", n, r32(CLK), r16(STATE), m, p))
  end

  -- episode screenshots: every 30 frames across the episode + resume
  if n >= 3560 and n <= 4880 and n % 30 == 0 then
    L.shot(string.format("ep_f%d.png", n))
  end

  if n == END_AT then
    L.log(string.format("EPEND_TOTAL %s", tostring(ep_end)))
    L.finish(0)
  end
end))
