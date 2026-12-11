-- probe_ffwd_pump.lua: empirical cluster-pump test for the limit-cinematic speedup.
-- The trigger recipe is identical to probe_ffwd_clock.lua (gauge pokes to 0xFF, MODE=2
-- Wait, four circles 150 apart; the fourth confirms the limit ~f3568). During the
-- episode window the 0x800F7F50-FA4 progression cluster is pumped: each complementary
-- pair's up-ramp HIGH half gets +DELTA and its down-ramp LOW half gets -DELTA every
-- frame, so the pair sum (25) - the invariant the offline characterization proved - is
-- preserved by construction. The game increments the cluster +2/8 frames, so a per-frame
-- additive pump compounds on top of it.
-- Question this run answers: does the cinematic accelerate, and does the battle resume
-- cleanly afterward (menu reopens, no desync)? PUMP=0 is the no-pump control.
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

-- complementary pairs: up-ramp (high half ramps 2->24) / down-ramp (low half 23->1)
local UP_I = {idx(0x800F7F6C), idx(0x800F7F94), idx(0x800F7FBC)}
local DN_I = {idx(0x800F7F54), idx(0x800F7F7C), idx(0x800F7FA4)}

local CONFIRM = tonumber(CONFIRM or 3568)
local PUMP = tonumber(PUMP or 0)
local DELTA = tonumber(PUMP_DELTA or 1)
local EP_LO = tonumber(EP_LO or 3600)
local EP_HI = tonumber(EP_HI or 4800)
local END_AT = tonumber(END_AT or 6600)

local lastmenu, lastpause = nil, nil
local ep_end = nil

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

  -- the pump: move both halves of a pair so the sum invariant holds, but ONLY while
  -- the pair is ramping (down-half >= DELTA+1, i.e. not yet at its floor of 1). This
  -- gates off the peak holds, the idle residual and the timer-driven static phase
  -- (all dn==1 or 0), so the pump never drives dn below 1 (no borrow corruption) and
  -- only ever speeds the counter-driven ramps.
  if PUMP == 1 and n >= EP_LO and n <= EP_HI then
    for i = 1, 3 do
      local dw = mem32[DN_I[i]]
      if (dw % 65536) >= (DELTA + 1) then
        mem32[UP_I[i]] = mem32[UP_I[i]] + DELTA * 65536
        mem32[DN_I[i]] = dw - DELTA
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
  lastmenu, lastpause = m, p

  -- episode end: first MENU->0000 (battle resumes) after the confirm
  if ep_end == nil and n > CONFIRM and m == 0x0000 and lastpause ~= nil then
    ep_end = n
    L.log(string.format("EPEND %d", n))
  end

  -- cluster ramp progression (up high half / down low half per pair)
  if n >= EP_LO - 240 and n <= EP_HI + 240 and n % 8 == 0 then
    local parts = {}
    for i = 1, 3 do
      local uw = mem32[UP_I[i]]
      local dw = mem32[DN_I[i]]
      parts[#parts + 1] = string.format("%d:%d/%d", i, math.floor(uw / 65536), dw % 65536)
    end
    L.log(string.format("C %d menu=%04x pause=%04x up/dn=%s", n, m, p, table.concat(parts, " ")))
  end

  if n == END_AT then
    L.log(string.format("EPEND_TOTAL %s", tostring(ep_end)))
    L.finish(0)
  end
end))