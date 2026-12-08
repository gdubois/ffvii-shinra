-- probe_gate.lua: clean gate-decision probe (no chunk hashing).
-- Logs menu word (0x800F3896), ATB mode (0x800F7DAA) and the gate decision
-- halfword (0x800F7DE8, bit0 = "pause this frame", set by the caller at
-- 0x800A3944 from the gate's return) every 5 frames across the battle tail.
-- Screenshots 10 frames after each menu-word transition so every menu id can
-- be matched to its screen. Forces Wait (2) at 0x800F7DAA from f19000.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local h = ffi.cast("uint16_t*", mem)
local prevmenu, shot_at = nil, nil
L.on_frame(L.safe(function(n)
  if n >= 19000 then h[0xF7DAA / 2] = 2 end
  if n < 20000 or n > 31500 then return end
  local menu = h[0xF3896 / 2]
  local gate = h[0xF7DE8 / 2]
  if prevmenu ~= nil and menu ~= prevmenu then
    L.log(string.format("F%d MENU %d->%d gate=%04x bit0=%d", n, prevmenu, menu, gate, gate % 2))
    shot_at = n + 10
  end
  if n % 5 == 0 then
    L.log(string.format("F%d menu=%d mode=%d gate=%04x bit0=%d", n, menu, h[0xF7DAA / 2], gate, gate % 2))
  end
  if shot_at and n == shot_at then
    L.shot("menu_" .. prevmenu .. "_" .. menu .. ".png")
    shot_at = nil
  end
  prevmenu = menu
end))
