-- probe_limtrig.lua: legit limit trigger + ffwd chord test, boot-start run.
-- The route (route_ext) walks the opening approach and starts the battle; this
-- probe stays idle until mode 0002, then mashes cross so the party deals damage
-- and the limit bars charge naturally (no byte forcing - forcing is the run6/8
-- artifact class, see work/qa_limitforce/NOTES.md). After a battle ends the probe
-- walks in direction cycles until the next encounter. The first time any party
-- bar passes the entry gate the mash stops, the settled command menu (cursor
-- rests on LIMIT) gets one circle to open the LIMIT submenu and a second to
-- confirm Braver, and L2+R2 is held while the episode clock 0x80051568 is
-- logged every 10 frames. Words: mode 0x800F7DAA, menu 0x800F3896, bars +0x0F
-- of the three party structs.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local MODE, MENU, CLK = 0x800F7DAA, 0x800F3896, 0x80051568
local P = { 0x8009C738, 0x8009C7BC, 0x8009C840 }
local DIRS = { B.UP, B.RIGHT, B.DOWN, B.LEFT }
local BATTLEFROM = tonumber(BATTLEFROM or 17000)
-- entry gate of the LIMIT row, observed: 0x7A (122) shows no row, 0xFE does
-- (limitforce run12); default unreachable so a run just observes charging
local GATE = tonumber(GATE or 0xFF)
local phase, dir_i, dir_from, mash_from, trig, opened = "wait", 1, 0, nil, nil, nil
local function clear_dir()
  if dir_i > 0 then pad.clearOverride(DIRS[dir_i]) end
end
local function max_bar()
  local m = 0
  for _, p in ipairs(P) do local b = r8(p + 0x0F) if b > m then m = b end end
  return m
end
local function start_walk(f)
  clear_dir()
  dir_i = 1
  dir_from = f
  pad.setOverride(DIRS[1])
  phase = "walk"
end
L.on_frame(function(f)
  if phase == "wait" then
    if f >= BATTLEFROM and r16(MODE) == 2 then
      phase = "fight"
      mash_from = f
      L.log(string.format("BAT f%d bar=%02X", f, max_bar()))
    elseif f >= BATTLEFROM + 6000 then
      start_walk(f)  -- battle never started: take over the walking
    end
  elseif phase == "walk" then
    if r16(MODE) == 2 then
      clear_dir()
      dir_i = 0
      phase = "fight"
      mash_from = f
      L.log(string.format("BAT f%d bar=%02X", f, max_bar()))
    elseif f - dir_from >= 300 then
      clear_dir()
      dir_i = dir_i % 4 + 1
      dir_from = f
      pad.setOverride(DIRS[dir_i])
    end
  elseif phase == "fight" then
    -- mash through open menus too: the settled cursor rests on Attack, so a
    -- stray circle confirms a normal attack (and keeps the bar charging);
    -- stopping the mash at menu open stalls the battle waiting for input
    if f - mash_from >= 24 then
      mash_from = f
      pad.setOverride(B.CIRCLE)
    end
    if (f - mash_from) == 6 then pad.clearOverride(B.CIRCLE) end
    if max_bar() >= GATE then
      phase = "menu"
      L.log(string.format("FULL f%d bar=%02X", f, max_bar()))
    elseif r16(MODE) ~= 2 then
      L.log(string.format("END f%d bar=%02X", f, max_bar()))
      start_walk(f)
    end
  elseif phase == "menu" then
    -- natural command menu is Attack/Magic/Item/Limit with the cursor resting
    -- on Attack (qa_limtrig2 trig_200: circle #1 swung a sword): three spaced
    -- DOWNs reach the Limit row, circle opens the submenu, second circle
    -- confirms Braver (limitforce run5). Spacing survives the slide-in press
    -- eating (limitforce run3).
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
      L.log(string.format("CONF f%d menu=%04X state=%04X", f, r16(MENU), r16(0x80095DD4)))
      pad.setOverride(B.L2)
      pad.setOverride(B.R2)
      phase = "chord"
      trig = f
    end
  elseif phase == "chord" then
    if (f - trig) % 10 == 0 then
      L.log(string.format("W f%d clk=%08X menu=%04X state=%04X", f, r32(CLK), r16(MENU), r16(0x80095DD4)))
    end
    if f - trig == 200 then L.shot("trig_200") end
    if f - trig == 600 then L.shot("trig_600") end
    if f - trig >= 900 then
      pad.clearOverride(B.L2)
      pad.clearOverride(B.R2)
      L.finish(0)
    end
  end
end)