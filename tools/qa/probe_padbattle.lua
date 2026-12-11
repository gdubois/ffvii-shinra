-- probe_padbattle.lua: per-frame log of every candidate pad word during a battle
-- chord hold: the four held-mask copies (0x8009AC5C/C60/6C/70) and the BATTLE.X
-- per-entity event words (0x800F83E0/E4). Which one carries L1+R1 while held?
local ffi = require("ffi")
local hw32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function rd(a) return hw32[math.floor((a - 0x80000000) / 4)] end
L.on_frame(function()
  L.log(string.format("F %d h5C=%08X h60=%08X h6C=%08X h70=%08X eR=%04X eL=%04X act=%04X",
    L.frame, rd(0x8009AC5C), rd(0x8009AC60), rd(0x8009AC6C), rd(0x8009AC70),
    rd(0x800F83E0) & 0xFFFF, rd(0x800F83E4) & 0xFFFF, rd(0x800F39E0) & 0xFFFF))
end)
L.on_frame(L.safe(function(n) if n > 21600 then L.finish(0) end end))
