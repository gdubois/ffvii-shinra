-- probe_opennav.lua: speed-independent opening driver. The frame-scheduled
-- routes (route_ext and friends) were tuned against one emulator speed; the
-- emulator runs uncapped, so on a faster host the whole opening finishes in
-- fewer wall seconds but the schedule's presses land inside the credits and
-- the run never reaches a battle (work/qa_hooklive1b, 2026-12-15: zero
-- CONFIRM lines at timeout 1200; a circle-only tap also never left the
-- title, work/qa_nav1). This probe ignores the schedule: from boot it taps
-- START on even 600-frame beats and CIRCLE on odd ones until the mode word
-- says battle (2), then leaves the pad alone for probe_limitconfirm.
-- Words: menu 0x800F3896, mode 0x800F7DAA.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local done, held, hold_until, held_btn = 0, false, 0, nil
L.on_frame(function(f)
  local mode = r16(0x800F7DAA)
  if mode == 2 then
    if done == 0 then
      done = 1
      print(string.format("NAV battle f%d menu=%04x", f, r16(0x800F3896)))
    end
    return
  end
  if done ~= 0 then return end
  if held then
    if f >= hold_until then
      pad.clearOverride(held_btn)
      held = false
    end
  elseif f % 600 == 0 then
    held_btn = (math.floor(f / 600) % 2 == 0) and B.START or B.CIRCLE
    pad.setOverride(held_btn)
    held, hold_until = true, f + 6
  end
end)