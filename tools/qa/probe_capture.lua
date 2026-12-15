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
local dirs = { B.UP, B.RIGHT, B.DOWN, B.LEFT }
L.on_frame(function(f)
  if f % 300 == 0 then
    L.log(string.format("f%d menu=%08x mode=%04x state=%04x clk=%08x", f, r16(0x800F3896), r16(0x800F7DAA), r16(0x80095DD4), r32(0x80051568)))
  end
  for fs, btn in (TAPS or ""):gmatch("(%d+):(%a+)") do
    if f == tonumber(fs) and not pressed then
      pressed = B[btn:upper()]
      until_f = f + 6
    end
  end
  if pressed and f >= until_f then pad.clearOverride(pressed) pressed = nil end
  local mode = r16(0x800F7DAA)
  if mode == 2 then
    if t0 == 0 then
      t0 = f
      walk = false
      L.log(string.format("BATTLE f%d", f))
    end
    local roff = f - t0
    if recipe[roff] and not pressed then
      pressed = B[recipe[roff]:upper()]
      until_f = f + 6
    end
    local st = r16(0x80095DD4)
    if st == 2 and ep == 0 then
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
    local phase = math.floor((f - WALKFROM) / 240) % 4
    if not pressed then
      pressed = dirs[phase + 1]
      until_f = f + 234
    end
  end
end)