-- probe_capture.lua: clean-boot-to-capture driver for hook QA on the image under test.
-- Phases, all logged:
--   NAV   TAPS ("frame:button,..." timeline) presses buttons at given frames (6-frame holds).
--   WALK  once LOAD is believed done (WALKFROM frame), mashes directions in a cycle until the
--         mode word says battle (0x800F7DAA == 2), so encounters are reachable from any position.
--   RECIPE from the battle frame: the qa_ffwd_clock four-circle limit recipe, offset onto the
--         battle frame (start press at +100, right at +2200, circles at +3106/+3262/+3418/+3574).
--   CAP   the first frame with state word (0x80095DD4) == 2 after the recipe: CAPLAGO frames
--         later, L.save_state(CAP) and finish, so --state-out lands mid-episode.
-- Words: menu 0x800F3896, mode 0x800F7DAA, state 0x80095DD4, clk 0x80051568.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a) local o = off(a) return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216 end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local WALKFROM = tonumber(WALKFROM or 0)
local CAPLAGO = tonumber(CAPLAGO or 200)
-- NAVFROM: cycled title-menu nav for clean boots past the unskippable credits
-- (PCSX-Redux ignores the skip button during them; ~210k frames, handoff §8). Every 400
-- frames press up-then-start (user playtest: cursor one up from Continue, START = New
-- Game). Stops at the field (mode 1), a battle (t0), or NAVSTOP; start presses during
-- the prologue movie double as a skip attempt.
-- 2026-12-17: DUMPS=f1,f2 writes 2MB of main RAM at those frames (prefix path
-- from DUMPPREFIX) - the with/without-input diff finds which words a scene
-- actually polls, when the known pad word is blind
local DUMPF = {}
for fs in (DUMPS or ""):gmatch("(%d+)") do DUMPF[tonumber(fs)] = true end
local NAVFROM = tonumber(NAVFROM or 0)
local NAVSTOP = tonumber(NAVSTOP or 0)
local pressed, until_f = nil, 0
local walk, t0, ep = false, 0, 0
-- RECIPE=limit (default): the qa_ffwd_clock four-circle recipe - circles walk the command-menu
--   cursor to the LIMIT row and confirm. RECIPE=summon: same frame offsets, magic-row path -
--   down to MAGIC, confirm, confirm the first summon, confirm the target. Adjust empirically
--   against the menu word (0x800F3896) logged every 300 frames.
local RECIPES = {
  limit = { [100] = "start", [2200] = "right",
    [3106] = "circle", [3262] = "circle", [3418] = "circle", [3574] = "circle" },
  summon = { [100] = "start",
    [3106] = "circle", [3262] = "circle", [3418] = "circle", [3574] = "circle" },
}
local recipe = RECIPES[RECIPE or "limit"]
local walkdirs = { B.RIGHT, B.RIGHT, B.UP }
L.on_frame(function(f)
  if DUMPF[f] and DUMPPREFIX then
    local fh = io.open(DUMPPREFIX .. string.format("_f%d.bin", f), "wb")
    if fh then
      fh:write(ffi.string(mem, 0x200000))
      fh:close()
      L.log(string.format("DUMP f%d", f))
    end
  end
  if f % 300 == 0 then
    L.log(string.format("f%d menu=%08x mode=%04x state=%04x clk=%08x", f, r16(0x800F3896), r16(0x800F7DAA), r16(0x80095DD4), r32(0x80051568)))
  end
  for fs, btn in (TAPS or ""):gmatch("(%d+):(%a+)") do
    if f == tonumber(fs) and not pressed then
      pressed = B[btn:upper()]
      until_f = f + 6
      pad.setOverride(pressed)
    end
  end
  if pressed and f == until_f - 2 then
    -- 2026-12-17: does the override reach the game's pad word at all? log it
    -- mid-hold so a no-effect press is distinguishable from an unseen one
    L.log(string.format("PAD f%d word=%08x", f, r32(0x80062D78)))
  end
  if pressed and f >= until_f then pad.clearOverride(pressed) pressed = nil end
  local mode = r16(0x800F7DAA)
  local menuw = r16(0x800F3896)
  if NAVFROM > 0 and f >= NAVFROM and (NAVSTOP == 0 or f < NAVSTOP) and t0 == 0
      and mode ~= 1 and not (mode == 2 and menuw == 0) then
    -- 2026-12-17: a 6-frame tap is blind if the scene samples the pad only at
    -- segment boundaries; NAVHOLD stretches the press (380 ~ continuous)
    local hold = tonumber(NAVHOLD or 6)
    local sf = (f - NAVFROM) % (hold + 400)
    if sf == 0 and not pressed then
      pressed = B.UP
      until_f = f + hold
      pad.setOverride(pressed)
    elseif sf == hold + 20 and not pressed then
      pressed = B.START
      until_f = f + hold
      pad.setOverride(pressed)
    end
  end
  -- boot garbage: the mode/state words read as 2 from unmapped RAM in the first
  -- seconds; gatehook's n > 1200 guard is the same contract (2026-12-17 crash:
  -- false BATTLE at f301 -> save_state mid-boot -> 0xC0000005)
  -- the title-menu context also reports mode 2 (menu word 4444 at f1200 on the
  -- 2026-12-17 boot run); a battle is mode 2 with no menu overlay
  if mode == 2 and menuw == 0 and f >= 1200 then
    if t0 == 0 then
      t0 = f
      walk = false
      L.log(string.format("BATTLE f%d", f))
    end
    local roff = f - t0
    if recipe[roff] and not pressed then
      pressed = B[recipe[roff]:upper()]
      until_f = f + 6
      pad.setOverride(pressed)
    end
    local st = r16(0x80095DD4)
    if st == 2 and mode == 2 and ep == 0 and f >= 1200 then
      ep = f
      L.log(string.format("EP f%d", f))
    elseif ep and f >= ep + CAPLAGO then
      L.log(string.format("CAP f%d clk=%08x", f, r32(0x80051568)))
      if pressed then pad.clearOverride(pressed) pressed = nil end
      L.save_state(CAP)
      L.finish(0)
    end
    return
  end
  if WALKFROM > 0 and f >= WALKFROM and t0 == 0 then
    walk = true
  end
  if walk then
    -- displacing walk: two rights per up (a closed square returns to the start
    -- step and the party never accumulates encounter steps)
    local phase = math.floor((f - WALKFROM) / 240) % 3
    if not pressed then
      pressed = walkdirs[phase + 1]
      until_f = f + 234
      pad.setOverride(pressed)
    end
  end
end)
