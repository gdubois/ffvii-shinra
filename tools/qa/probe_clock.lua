-- probe_clock.lua: is 0x80051568 the limit-cinematic pacer? Fork of probe_limcin
-- with the chord replaced by a raw per-frame clock jump: after the Braver confirm
-- the run observes the window for 1000 frames (slope baseline), then adds JUMP to
-- the clock word every frame for 2000 frames, then observes 1500 more. The handoff
-- calls 0x80051568 a free-running counter decoupled from animation; this is the
-- first direct test of that claim (sessions 14/15 only poked the wait counter and
-- the beat state word, and the hook arms only amplified the dispatcher store).
-- If the cinematic ends early (ep/mode leave 2) inside the jump window, the clock
-- word gates episode pacing and a Lua-side or DS-side amplification can ship the
-- speed-up; if ep/clk behave exactly like the control, the claim holds.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w32(a, v)
  local o = off(a)
  mem[o] = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216)
end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local MODE, MENU, CLK = 0x800F7DAA, 0x800F3896, 0x80051568
local STATE, EP = 0x80095DD4, 0x8009C560
local P = { 0x8009C738, 0x8009C7BC, 0x8009C840 }
local JUMP = tonumber(JUMP or 50)
local WZ = tonumber(WZ or 0)  -- 1: zero all three script-VM wait counters every frame
local WCB = 0x8015184C       -- slot-0 cursor+counter pair; stride 4 per session 15
local BATTLEFROM = tonumber(BATTLEFROM or 17000)
local OBSERVE, JUMPN = 1000, 2000
local phase, mash_from, trig, opened = "wait", nil, nil, nil
L.on_frame(function(f)
  if phase == "wait" then
    if f >= BATTLEFROM and r16(MODE) == 2 then
      phase = "fight"
      mash_from = f
      for _, p in ipairs(P) do mem[off(p + 0x0F)] = 0xFF end
      L.log(string.format("BAT f%d bar poked", f))
    end
  elseif phase == "fight" then
    if f - mash_from >= 24 then
      mash_from = f
      pad.setOverride(B.CIRCLE)
    end
    if (f - mash_from) == 6 then pad.clearOverride(B.CIRCLE) end
    if r16(MENU) == 1 then
      phase = "menu"
    elseif r16(MODE) ~= 2 then
      L.log(string.format("END f%d", f))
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
      pad.setOverride(B.CIRCLE)
    elseif opened and f == opened + 272 then
      pad.clearOverride(B.CIRCLE)
    elseif opened and f == opened + 400 then
      pad.setOverride(B.CIRCLE)
    elseif opened and f == opened + 412 then
      pad.clearOverride(B.CIRCLE)
      trig = f
      phase = "jump"
      L.log(string.format("CONF f%d clk=%08X st=%04X ep=%04X menu=%04X jump=%d",
        f, r32(CLK), r16(STATE), r16(EP), r16(MENU), JUMP))
    end
  elseif phase == "jump" then
    if JUMP > 0 then w32(CLK, r32(CLK) + JUMP) end
    if WZ > 0 then
      for s = 0, 2 do mem[off(WCB + s * 4 + 2)] = 0; mem[off(WCB + s * 4 + 3)] = 0 end
    end
    if (f - trig) % 5 == 0 then
      L.log(string.format("J f%d menu=%04X st=%04X ep=%04X clk=%08X",
        f, r16(MENU), r16(STATE), r16(EP), r32(CLK)))
    end
    if (f - trig) == 100 then L.shot("cin_100") end
    if (f - trig) == 300 then L.shot("cin_300") end
    -- episode end = the command menu reopens (st/ep never reset, proven 2026-12-18;
    -- the word reads FFFF while closed, 1 while open, as in the menu phase)
    if r16(MENU) == 1 then
      L.log(string.format("MENU-AT f%d +%d menu=%04X clk=%08X", f, f - trig, r16(MENU), r32(CLK)))
      L.shot("menu_back")
      phase = "done"
    end
    if f - trig >= JUMPN then
      L.log(string.format("JUMP-OUT f%d +%d menu=%04X clk=%08X", f, f - trig, r16(MENU), r32(CLK)))
      L.shot("jump_out")
      phase = "done"
    end
  elseif phase == "done" then
    if (f - trig) % 10 == 0 then
      L.log(string.format("D f%d menu=%04X st=%04X ep=%04X clk=%08X",
        f, r16(MENU), r16(STATE), r16(EP), r32(CLK)))
    end
    if f - trig >= JUMPN + 600 then L.finish(0) end
  end
end)