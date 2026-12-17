-- probe_limcin.lua: limit-cinematic chord A/B, boot-start run on a hooked build.
-- Fork of probe_limtrig with two changes: (1) the party limit bars are poked to
-- 0xFF at the first battle frame (a data poke - the menu builder reads the bar
-- from RAM every frame, proven visible by limitforce run5/12) so the LIMIT row
-- is reachable without an encounter farm; (2) after the Braver confirm the run
-- logs the beat word 0x80095DD4, the episode-mode halfword 0x8009C560, the
-- decoded pad word 0x80062D78 and the clock 0x80051568 every 10 frames for
-- 4000 frames with the chord OFF for the first 1000, HELD f1000..2999, OFF
-- after: one run separates hook-inert from hook-amplifying on the limit class
-- and shows which word values a real limit episode passes through (the v2 cave
-- bails unless the beat word reads 2; the results-class episode read 4).
-- Words: mode 0x800F7DAA, menu 0x800F3896, bars +0x0F of the three party
-- structs; confirm is circle (cross is not confirm in the command menu).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w8(a, v) mem[off(a)] = v end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local MODE, MENU, CLK = 0x800F7DAA, 0x800F3896, 0x80051568
local STATE, EP, PADW = 0x80095DD4, 0x8009C560, 0x80062D78
-- count-diagnostic cave words (ffwd_skip.COUNT_CHECK): ENT = gate entries,
-- AMP = calls past both guards; both live inside the claimed cave span
local ENT, AMP = 0x800F1EB8, 0x800F1EBC
local P = { 0x8009C738, 0x8009C7BC, 0x8009C840 }
local BATTLEFROM = tonumber(BATTLEFROM or 17000)
local phase, mash_from, trig, opened = "wait", nil, nil, nil
local function max_bar()
  local m = 0
  for _, p in ipairs(P) do local b = r8(p + 0x0F) if b > m then m = b end end
  return m
end
L.on_frame(function(f)
  if phase == "wait" then
    if f >= BATTLEFROM and r16(MODE) == 2 then
      phase = "fight"
      mash_from = f
      for _, p in ipairs(P) do w8(p + 0x0F, 0xFF) end
      L.log(string.format("BAT f%d bar=%02X poked", f, max_bar()))
    end
  elseif phase == "fight" then
    -- one circle tap opens the command menu on the first party turn; the bar
    -- poke already passed the LIMIT-row gate, so go straight to the menu phase
    if f - mash_from >= 24 then
      mash_from = f
      pad.setOverride(B.CIRCLE)
    end
    if (f - mash_from) == 6 then pad.clearOverride(B.CIRCLE) end
    if r16(MENU) == 1 then
      -- the settled cursor rests on Attack; hand over to the menu phase, which
      -- walks DOWN to the poked LIMIT row (mashing here would confirm Attack)
      phase = "menu"
    elseif r16(MODE) ~= 2 then
      L.log(string.format("END f%d bar=%02X", f, max_bar()))
      phase = "wait"
      BATTLEFROM = f + 100
    end
  elseif phase == "menu" then
    if opened == nil and r16(MENU) == 1 then
      opened = f
    elseif opened and f == opened + 80 then
      L.shot("menu_settled")
    elseif opened and (f == opened + 100 or f == opened + 130 or f == opened + 160) then
      pad.setOverride(B.DOWN)
    elseif opened and (f == opened + 106 or f == opened + 136 or f == opened + 166) then
      pad.clearOverride(B.DOWN)
    elseif opened and f == opened + 260 then
      pad.setOverride(B.CIRCLE)  -- confirm the Limit row
    elseif opened and f == opened + 272 then
      pad.clearOverride(B.CIRCLE)
    elseif opened and f == opened + 400 then
      pad.setOverride(B.CIRCLE)  -- confirm Braver in the submenu
    elseif opened and f == opened + 412 then
      pad.clearOverride(B.CIRCLE)
      L.log(string.format("CONF f%d menu=%04X st=%04X ep=%04X ent=%08X amp=%08X",
        f, r16(MENU), r16(STATE), r16(EP), r32(ENT), r32(AMP)))
      trig = f
      phase = "chord"
    end
  elseif phase == "chord" then
    if f == trig + 1000 then pad.setOverride(B.L2); pad.setOverride(B.R2) end
    if f == trig + 3000 then pad.clearOverride(B.L2); pad.clearOverride(B.R2) end
    if (f - trig) % 10 == 0 then
      L.log(string.format("C f%d st=%04X ep=%04X pad=%08X clk=%08X ent=%08X amp=%08X",
        f, r16(STATE), r16(EP), r32(PADW), r32(CLK), r32(ENT), r32(AMP)))
    end
    if f - trig == 500 then L.shot("cin_500") end
    if f - trig == 1500 then L.shot("cin_1500") end
    if f - trig == 2500 then L.shot("cin_2500") end
    if f - trig >= 4000 then L.finish(0) end
  end
end)