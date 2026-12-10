-- probe_ffwd_diag.lua -- dumps the raw pad words the ffwd hook gates on,
-- so the gate's address/mask can be checked against reality (2026-12-10).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local hw = ffi.cast("uint16_t*", mem)
local function rd16(a) return hw[math.floor((a - 0x80000000) / 2)] end
L.on_frame(function()
  if L.frame % 60 == 0 then
    L.log(string.format("F %d R1=%04X L1=%04X CLK=%04X menu=%04X",
      L.frame, rd16(0x800F83E0), rd16(0x800F83E4), rd16(0x800F7DB4), rd16(0x800F3896)))
  end
end)
