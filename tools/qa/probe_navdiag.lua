-- probe_navdiag.lua: word/shot diagnostic for clean-boot menu navigation.
-- No taps by default: logs the menu/mode words every DIAG frames and shoots every
-- SHOT frames so a headless run reveals where the nav stands. TAPS (optional,
-- "frame:button,frame:button,...") presses buttons at given frames for 6 frames.
-- Words: menu 0x800F3896, mode 0x800F7DAA (0x800F7DAA=2 is battle).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local DIAG = tonumber(DIAG or 120)
local pressed, until_f = nil, 0
L.on_frame(function(f)
  if f % DIAG == 0 then
    L.log(string.format("f%d menu=%08x mode=%04x", f, r16(0x800F3896), r16(0x800F7DAA)))
  end
  if pressed and f >= until_f then
    pad.clearOverride(pressed)
    pressed = nil
  end
  for fs, btn in (TAPS or ""):gmatch("(%d+):(%a+)") do
    if f == tonumber(fs) then
      pressed = B[btn:upper()]
      until_f = f + 6
      pad.setOverride(pressed)
    end
  end
end)