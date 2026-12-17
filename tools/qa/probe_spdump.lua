-- probe_spdump.lua: mid-cinematic scratchpad/IRAM dump. At f19500 (inside the
-- opening-battle Braver window) every word of 0x1F800000 (4 KB scratchpad
-- window) and 0x1F801000 (2 KB IRAM window) is read through the emulator
-- memory helper and logged as hex; offline disassembly then answers whether
-- the episode clock writer 0x80051568 lives in resident scratch/IRAM code
-- (session 10 census covered main RAM only). Unreadable base -> SPERR line.
-- Fork of probe_limcin (same boot-start recipe: bar poke, circle-confirm Braver,
-- chord f+1000..2999) with two changes: (1) the script VM's slot-0 wait counter
-- 0x8015184E (cursor 0x8015184C; the qa_ffwd_script run observed both live in
-- the limit episode) is zeroed EVERY FRAME while PUMP=1 and the chord window
-- is open, so the f4 handler (0x800BD29C) sees zero and advances the cursor at
-- max step rate instead of burning the blob's hold byte; (2) the C log line
-- carries the cursor and wait counter instead of the count-diagnostic cave
-- words. Data pokes only - no code hook, no build dependency: the poke-void
-- gotcha applies to code writes, not data. Control arm: PUMP=0 (or unset).
-- Expected discriminator: with PUMP the cursor walks the blob much faster and
-- the episode's st/ep words leave the cinematic earlier; wall-clock payoff is
-- the open question this run answers (the display-rebuild path may bottleneck
-- independently - findings "Script-blob decode", unproven point 1).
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
local function w16(a, v) local o = off(a) mem[o] = v % 256; mem[o + 1] = math.floor(v / 256) end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local MODE, MENU, CLK = 0x800F7DAA, 0x800F3896, 0x80051568
local STATE, EP, PADW = 0x80095DD4, 0x8009C560, 0x80062D78
local CUR, WAITC = 0x8015184C, 0x8015184E
-- slot stride 4 (cursor u16 + counter u16 per slot, the qa_ffwd_script layout);
-- log all three pairs: the control run froze slot 0 at 000C for the whole
-- opening-battle Braver window, so the class may ride another slot
local function pairs6()
  local t = {}
  for s = 0, 2 do
    t[s + 1] = string.format("c%d=%04X w%d=%04X", s, r16(CUR + 4 * s), s, r16(WAITC + 4 * s))
  end
  return table.concat(t, " ")
end
PUMP = 0
local P = { 0x8009C738, 0x8009C7BC, 0x8009C840 }
local BATTLEFROM = tonumber(BATTLEFROM or 17000)
local phase, mash_from, trig, opened = "wait", nil, nil, nil
local maxcur, reset_logged = 0, false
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
    if f - mash_from >= 24 then
      mash_from = f
      pad.setOverride(B.CIRCLE)
    end
    if (f - mash_from) == 6 then pad.clearOverride(B.CIRCLE) end
    if r16(MENU) == 1 then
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
      L.log(string.format("CONF f%d menu=%04X st=%04X ep=%04X cur=%04X wc=%04X",
        f, r16(MENU), r16(STATE), r16(EP), r16(CUR), r16(WAITC)))
      trig = f
      phase = "chord"
    end
  elseif phase == "chord" then
    if f == trig + 1000 then pad.setOverride(B.L2); pad.setOverride(B.R2) end
    if f == trig + 3000 then pad.clearOverride(B.L2); pad.clearOverride(B.R2) end
    if f == 19500 then
      local ok, err = pcall(function()
        for _, base in ipairs({ { 0x1F800000, 0x1000 }, { 0x1F801000, 0x800 } }) do
          local b, n = base[1], base[2]
          for o = 0, n - 4, 4 do
            local w = PCSX.readMemory and PCSX.readMemory(b + o, 4) or nil
            if w == nil then
              L.log(string.format('SPERR base=%08X o=%04X', b, o))
              return
            end
            L.log(string.format('SP %08X %08X', b + o, w))
          end
        end
        L.log('SPDONE')
      end)
      if not ok then L.log(string.format('SPERR %s', err)) end
    end
    local cur = r16(CUR)
    if cur > maxcur then maxcur = cur end
    if not reset_logged and maxcur >= 8 and cur < maxcur - 8 then
      reset_logged = true
      L.log(string.format("RESET f%d cur=%04X max=%04X st=%04X ep=%04X", f, cur, maxcur, r16(STATE), r16(EP)))
    end
    if (f - trig) % 10 == 0 then
      L.log(string.format("C f%d st=%04X ep=%04X pad=%08X clk=%08X cur=%04X wc=%04X %s",
        f, r16(STATE), r16(EP), r32(PADW), r32(CLK), cur, r16(WAITC), pairs6()))
    end
    if f - trig == 500 then L.shot("cin_500") end
    if f - trig == 1500 then L.shot("cin_1500") end
    if f - trig == 2500 then L.shot("cin_2500") end
    if f - trig >= 4000 then L.finish(0) end
  end
end)
