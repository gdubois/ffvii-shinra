-- probe_limitpause.lua: verify edit 4 (limits/counters queue a pause) on a legitimate
-- limit. Loads a battle state, forces every limit gauge full (the entity gauge bytes
-- gate the LIMIT row; the party-struct bar follows), puts the ATB mode on Wait (2),
-- then the route opens the command menu (cursor lands on LIMIT), picks it and
-- confirms a limit. Verdict from RAM, not screenshots (gotchas 2026-12-10):
--   * a gauge 0xFF -> 0x00 after the confirm  = the limit really executed
--   * menu word 0000 (menu closed, animation playing) with pause 0x800F7DE8 bit0 = 1
--     for the whole window = the clock froze for the limit (edit 4 working in Wait)
--   * bit0 = 0 through the window = the clock ran = regression
-- Disc 3 note: the party-struct base 0x8009C738 holds the Cloud/Barret/Tifa roster,
-- NOT the battle party (Cloud/Yuffie/Vincent): the entity gauges are the live gate.
-- Vars: CONFIRM (frame the second circle lands), WINDOW (frames of animation to judge).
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
local CONFIRM = tonumber(CONFIRM or 3468)
local WINDOW = tonumber(WINDOW or 1500)
local SHOTLO = tonumber(SHOTLO or 0)
local SHOTHI = tonumber(SHOTHI or 0)
local MODEAT = tonumber(MODEAT or 0)
local T0FIX = tonumber(T0FIX or 0)
local JUDGEALL = tonumber(JUDGEALL or 0)

local t0, frozen, running, consumed = nil, 0, 0, false
local function bars()
  local t = {}
  for i = 0, 2 do
    t[#t + 1] = string.format("%02x/%02x", r8(GAUGE[i + 1]),
      r8(PARTY + i * STRIDE + 0x0F))
  end
  return table.concat(t, " ")
end
L.on_frame(L.safe(function(n)
  if n >= 100 and n % 300 == 0 and (MODEAT == 0 or n < MODEAT) then
    mem[off(MODE)] = 2      -- Wait: the mode the pause feature targets
    mem[off(MODE) + 1] = 0
  end
  if MODEAT > 0 and n == MODEAT then
    mem[off(MODE)] = 1      -- Active: menu-hold off, only edit 4 can freeze
    mem[off(MODE) + 1] = 0
    L.log(string.format("MODEAT %d mode=%04x", n, r16(MODE)))
  end
  if n >= 200 and n < CONFIRM and n % 60 == 0 then
    for i = 0, 2 do
      mem[off(GAUGE[i + 1])] = 0xFF
      mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
    end
  end
  if n % 10 == 0 and n >= 300 then
    L.log(string.format("F %d menu=%04x pause=%04x mode=%04x actor=%08x %s",
      n, r16(MENU), r16(PAUSE), r16(MODE), r32(ACTOR), bars()))
  end
  if n == CONFIRM + 400 then
    for i = 0, 2 do
      if r8(GAUGE[i + 1]) == 0x00 then consumed = true end
    end
    L.log(string.format("CONSUMED %s at %d %s", tostring(consumed), n, bars()))
  end
  if T0FIX > 0 then
    if n == T0FIX then t0 = T0FIX end
  elseif n >= CONFIRM and t0 == nil and r16(MENU) == 0x0000 then t0 = n end
  if t0 and n <= t0 + WINDOW then
    if n % 10 == 0 then
      if JUDGEALL == 1 or r16(MENU) == 0x0000 then
        if r8(PAUSE) % 2 == 1 then frozen = frozen + 1 else running = running + 1 end
      end
    end
  end
  if SHOTLO > 0 and n >= SHOTLO and n <= SHOTHI and n % 60 == 0 then
    L.shot(string.format("anim_f%d.png", n))
  end
  if t0 and n == t0 + WINDOW then
    L.log(string.format("VERDICT frozen=%d running=%d consumed=%s -> %s",
      frozen, running, tostring(consumed),
      (frozen > 0 and running == 0) and "PAUSED" or ((running > 0) and "FLOW" or "INCONCLUSIVE")))
    L.finish(0)
  end
  if t0 == nil and n == CONFIRM + WINDOW then
    L.log("NOANIM menu never closed after CONFIRM - route missed the confirm press")
  end
end))
