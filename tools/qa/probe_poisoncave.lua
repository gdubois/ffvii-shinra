-- probe_poisoncave.lua: runtime-liveness A/B over the ffwd_amp cave span.
-- Fork of probe_limcin with the count-diagnostic words dropped and a data poke
-- of 0xDEADBEEF over 0x8004A700..0x8004A77F (32 words) re-applied EVERY frame
-- from the first battle frame on: if any live code reads or walks the span
-- (callback chain, base+offset buffer, string table), the poison changes the
-- episode's behavior; a truly dead span leaves the log identical to the
-- clean control run (same image, same probe minus the poke). The poke is a
-- data poke, the one evidence class valid on PCSX-Redux's dynarec.
-- Words: mode 0x800F7DAA, menu 0x800F3896, bars +0x0F of the three party
-- structs; confirm is circle. Chord window identical to probe_limcin: OFF for
-- the first 1000 frames past CONF, held f+1000..2999, OFF after.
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
local function w32(a, v)
  local o = off(a)
  mem[o] = v & 0xFF
  mem[o + 1] = (v >> 8) & 0xFF
  mem[o + 2] = (v >> 16) & 0xFF
  mem[o + 3] = (v >> 24) & 0xFF
end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local MODE, MENU, CLK = 0x800F7DAA, 0x800F3896, 0x80051568
local STATE, EP, PADW = 0x80095DD4, 0x8009C560, 0x80062D78
local POISON, POISON_WORDS = 0x8004A700, 32
local P = { 0x8009C738, 0x8009C7BC, 0x8009C840 }
local BATTLEFROM = tonumber(BATTLEFROM or 17000)
local phase, mash_from, trig, opened = "wait", nil, nil, nil
local function max_bar()
  local m = 0
  for _, p in ipairs(P) do local b = r8(p + 0x0F) if b > m then m = b end end
  return m
end
L.on_frame(function(f)
  if phase ~= "wait" then
    for i = 0, POISON_WORDS - 1 do w32(POISON + i * 4, 0xDEADBEEF) end
  end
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
      L.log(string.format("CONF f%d menu=%04X st=%04X ep=%04X", f, r16(MENU), r16(STATE), r16(EP)))
      trig = f
      phase = "chord"
    end
  elseif phase == "chord" then
    if f == trig + 1000 then pad.setOverride(B.L2); pad.setOverride(B.R2) end
    if f == trig + 3000 then pad.clearOverride(B.L2); pad.clearOverride(B.R2) end
    if (f - trig) % 10 == 0 then
      L.log(string.format("C f%d st=%04X ep=%04X pad=%08X clk=%08X",
        f, r16(STATE), r16(EP), r32(PADW), r32(CLK)))
    end
    if f - trig == 500 then L.shot("cin_500") end
    if f - trig == 1500 then L.shot("cin_1500") end
    if f - trig == 2500 then L.shot("cin_2500") end
    if f - trig >= 4000 then L.finish(0) end
  end
end)
