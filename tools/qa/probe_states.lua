-- probe_states.lua: dump main RAM in two battle menu states for a RAM diff.
-- Route route_states2.txt: main menu open at ~F19000, submenu open at ~F22000.
-- SUPERSEDED by probe_wait.lua: 0x3ED5/0x1C4B below are the pre-RE wrong offsets
-- (mode is guest 0x800F7DAA, menu 0x800F3896); kept only as the record of the
-- false verdicts they produced. Do not use for QA.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local h = ffi.cast("uint16_t*", mem)
L.on_frame(L.safe(function(n)
  if n > 6000 then ffi.cast("uint16_t*", mem)[0x3ED5] = 2 end
  if n == 20500 then L.dump_ram("ram_main.bin") L.log("F20500 dumped") end
  if n == 22500 then L.dump_ram("ram_sub.bin") L.log("F22500 dumped") end
  if n % 600 == 0 then
    L.log(string.format("F%d menu=%04x mode=%04x", n, h[0x1C4B], h[0x3ED5]))
  end
end))