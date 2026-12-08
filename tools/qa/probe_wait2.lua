-- probe_wait2.lua: ground truth for the SAC wait gate.
-- Dumps RAM in three states (field, battle with command menu open, submenu open)
-- and logs the menu halfword / mode / pause flag / animation timer every 60 frames.
-- SUPERSEDED by probe_wait.lua: 0x3ED5/0x1C4B below are the pre-RE wrong offsets
-- (mode is guest 0x800F7DAA, menu 0x800F3896); kept only as the record of the
-- false verdicts they produced. Do not use for QA.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local h = ffi.cast("uint16_t*", mem)
L.on_frame(L.safe(function(n)
  if n > 6000 then ffi.cast("uint16_t*", mem)[0x3ED5] = 2 end
  if n == 19000 then L.dump_ram("ram_field.bin") L.log("F19000 dumped") end
  if n == 21500 then L.dump_ram("ram_closed.bin") L.log("F21500 dumped") end
  if n == 25800 then L.dump_ram("ram_main2.bin") L.log("F25800 dumped") end
  if n == 23300 then L.dump_ram("ram_main.bin") L.log("F23300 dumped") end
  if n == 24800 then L.dump_ram("ram_sub.bin") L.log("F24800 dumped") end
  if n < 18000 or n > 26500 or n % 60 ~= 0 then return end
  L.log(string.format("F%d menu=%04x mode=%04x pause=%08x timer=%08x", n,
      h[0x1C4B], h[0x3ED5], w[0xE78], w[0xE79]))
end))
