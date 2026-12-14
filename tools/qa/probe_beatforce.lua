-- probe_beatforce.lua: beat-word force test - the phase machine's frame index is RAM-resident.
-- Static RE (2026-12-14) decoded the boot-EXE cutscene beat machine around the gp struct
-- (gp = 0x80095D40): state word gp+0x94 (0x80095DD4, five values), beat word gp+0x168
-- (0x80095EA8, signed 16-bit frame index), delta gp+0x2D4 (0x80096014, +/-6 per tick), budget
-- gp+0x164 (0x80095F24, init 0x64), flag gp+0x170 (0x80095EB0), trigger byte 0x800697F7, gate
-- word 0x80062D7E. SUB_212A8 (0x800212A8, states 2/3) does beat += delta every tick; state 2
-- counts down until the 2->3 trigger (gate&0x820 && beat==0 && trigger byte==5) flips delta
-- sign; state 3 counts up until beat >= 256 -> beat=255, state=4 -> core case C emits the beat
-- word into the display record -> state=5 -> tail cleanup (0x80022DE0) resets the struct.
-- The beat word is emitted into the display record every frame (0x800215B4-C4, 0x800215DC-FC),
-- so it is on the visible path - but no pump test ever touched it (qa_pump*/qa_saw/qa_ffwd_acc
-- hit other words; dead-end #14's enumeration missed it because its writers are sub-handlers,
-- not the dispatcher). This run: FORCE=0 control (trajectory only), FORCE=1 forces beat=255
-- while state==3 (collapses the state-3 count-up), FORCE=2 forces beat=0 while state==2
-- (arrives at the 2->3 trigger early), FORCE=3 both. Question: does the episode window move?
-- Vars: FORCE (0..3), EP_LO, EP_HI, CONFIRM, END_AT.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r8(a) return mem[off(a)] end
local function w16(a, v) local o = off(a) v = v % 65536 mem[o] = v % 256 mem[o + 1] = math.floor(v / 256) end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE = 0x800F3896, 0x800F7DE8, 0x800F7DAA
local STATE, BEAT, DELTA = 0x80095DD4, 0x80095EA8, 0x80096014
local TRIG, GATE, FLAG, BUDGET = 0x800697F7, 0x80062D7E, 0x80095EB0, 0x80095F24

local CONFIRM = tonumber(CONFIRM or 3568)
local FORCE = tonumber(FORCE or 0)
local EP_LO = tonumber(EP_LO or 3500)
local EP_HI = tonumber(EP_HI or 4950)
local END_AT = tonumber(END_AT or 6600)

local lastmenu, lastpause = nil, nil
local laststate = nil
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

  local st, bt = r16(STATE), r16(BEAT)

  -- the force: collapse the state-3 count-up / arrive at the 2->3 trigger early
  if FORCE >= 1 and st == 3 and bt < 255 then w16(BEAT, 255) bt = 255 end
  if FORCE >= 2 and st == 2 then w16(BEAT, 0) bt = 0 end

  -- episode-boundary timeline (markers as in probe_ffwd_acc.lua)
  local m, p = r16(MENU), r16(PAUSE)
  if lastmenu ~= nil and m ~= lastmenu then
    L.log(string.format("MENU %d %04x -> %04x", n, lastmenu, m))
  end
  if lastpause ~= nil and (p % 2) ~= (lastpause % 2) then
    L.log(string.format("PAUSE %d %04x -> %04x", n, lastpause, p))
  end
  if n > CONFIRM and m ~= 0x0000 then ep_started = true end
  lastmenu, lastpause = m, p
  if ep_end == nil and ep_started and m == 0x0000 and lastpause ~= nil then
    ep_end = n
    L.log(string.format("EPEND %d", n))
  end

  -- beat-machine trajectory: state transitions anywhere, dense inside the window
  if laststate ~= nil and st ~= laststate then
    L.log(string.format("ST %d %s -> %s (beat=%d delta=%d trig=%d gate=%04x)",
      n, tostring(laststate), tostring(st), r16(BEAT), r16(DELTA), r8(TRIG), r16(GATE)))
  end
  laststate = st
  if n >= EP_LO and n <= EP_HI and n % 6 == 0 then
    L.log(string.format("B %d st=%d beat=%d delta=%d trig=%d gate=%04x flag=%d bud=%d menu=%04x",
      n, st, bt, r16(DELTA), r8(TRIG), r16(GATE), r8(FLAG), r16(BUDGET), m))
  elseif n % 120 == 0 then
    L.log(string.format("S %d st=%d beat=%d menu=%04x", n, st, bt, m))
  end

  -- episode screenshots: every 30 frames across the episode + resume, for visual comparison
  if n >= 3560 and n <= 4880 and n % 30 == 0 then
    L.shot(string.format("ep_f%d.png", n))
  end

  if n == END_AT then
    L.log(string.format("FORCE %d EPEND_TOTAL %s", FORCE, tostring(ep_end)))
    L.finish(0)
  end
end))
