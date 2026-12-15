-- probe_limitconfirm.lua: cold-boot-safe limit-confirm driver. Once a live battle
-- is detected (mode word 2 with sane menu word), re-assert the forced limit bars
-- (party struct +0x0F and the entity gauge bytes, every 60 frames) so the LIMIT
-- row is present; the moment the command menu is idle (0003) drive the on-screen
-- confirm recipe (four circle presses 150 frames apart, the 4th confirming LIMIT)
-- through pad overrides, then leave the pad alone. Deliberately does NOT poke the
-- ATB mode word: probe_setlimit's mode=2 poke at f100 corrupts the cold-boot
-- opening (work/qa_hookstate*, 2026-12-15).
-- Words: menu 0x800F3896, mode 0x800F7DAA. Party 0x8009C738 stride 0x84;
-- gauges 0x800F5E6A/9E/D2.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0 - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local armed, t0, presses = 0, 0, 0
local held, hold_until = false, 0
L.on_frame(function(f)
  local menu, mode = r16(0x800F3896), r16(0x800F7DAA)
  if mode == 2 and menu ~= 0xCEF0 then
    if f % 60 == 0 then
      for i = 0, 2 do
        mem[off(PARTY + i * STRIDE + 0x0F)] = 0xFF
        mem[off(GAUGE[i + 1])] = 0xFF
      end
    end
    if armed == 0 and menu == 0x0003 then
      armed, t0, presses = 1, f, 0
      print(string.format("CONFIRM armed f%d", f))
    end
  end
  if armed == 0 then return end
  local d = f - t0
  if held then
    if f >= hold_until then
      pad.clearOverride(B.CIRCLE)
      held = false
      print(string.format("CONFIRM press%d f%d", presses, f))
    end
  elseif presses < 4 and d >= presses * 150 then
    pad.setOverride(B.CIRCLE)
    held, hold_until, presses = true, f + 6, presses + 1
  elseif presses >= 4 and d >= 4 * 150 + 12 then
    armed = 2
    print(string.format("CONFIRM done f%d", f))
  end
end)