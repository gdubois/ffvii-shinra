-- probe_chord.lua: reactive L2+R2 chord window over a live beat-machine episode.
-- CHORD=1 (default): from the first frame with STATE==2, hold L2+R2 (pad override)
--   until STATE leaves 2 or 900 frames elapse. CHORD=0: control arm, no override.
-- The driver clears pad overrides before every frame's probe callbacks, so re-asserting
-- from on_frame keeps the chord alive across frames. Logs a line every 10 frames plus
-- EP_START/EP_HOLD_END/EP_END markers. No cave counters are read: the 2026-12-15
-- qa_nav1 finding showed the old counter region (0x8004BB78..) is live game string
-- data at runtime, and the counters were removed from the cave with it.
local STATE, MENU = 0x80095DD4, 0x800F3896
local CLK = 0x80051568
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local function rd(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + (a - 0x80000000))[0] end
local chord, t0, held = false, 0, false
L.on_frame(function(f)
  if f % 10 == 0 then
    L.log(string.format("f%d state=%04x clk=%08x menu=%04x gate=%08x padw=%04x",
      f, rd(STATE) & 0xFFFF, rd(CLK), rd(MENU), rd(0x8003D854), rd(0x80062D78)))
  end
  local st = rd(STATE) & 0xFFFF
  if st == 2 and not chord then
    chord, t0 = true, f
    L.log(string.format("EP_START f%d", f))
  elseif chord and st ~= 2 then
    L.log(string.format("EP_END f%d (state=%04x)", f, st))
    if held then pad.clearOverride(B.L2); pad.clearOverride(B.R2); held = false end
    chord = false
  end
  if chord and CHORD ~= 0 and f - t0 <= 900 then
    if not held then pad.setOverride(B.L2); pad.setOverride(B.R2); held = true end
    if f - t0 == 900 then
      L.log(string.format("EP_HOLD_END f%d", f))
      pad.clearOverride(B.L2); pad.clearOverride(B.R2); held = false
    end
  elseif chord and held and f - t0 > 900 then
    pad.clearOverride(B.L2); pad.clearOverride(B.R2); held = false
  end
end)