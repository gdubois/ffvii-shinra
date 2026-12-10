-- probe_hookram.lua -- reads the hook site (0x800A3934), the cave head and the
-- pad words from RAM every 60 frames during the opening battle (qa_ffwd3).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local hw = ffi.cast("uint16_t*", mem)
local function rd16(a) return hw[math.floor((a - 0x80000000) / 2)] end
local function rd32(a) return rd16(a) | (rd16(a + 2) << 16) end
L.on_frame(function()
  if L.frame % 60 ~= 0 then return end
  L.log(string.format("F %d site=%08X cave=%08X R1=%04X L1=%04X CLK=%04X",
    L.frame, rd32(0x800A3934), rd32(0x800D152C), rd16(0x800F83E0), rd16(0x800F83E4), rd16(0x800F7DB4)))
end)
