-- probe_ramdmp.lua: full-dump used RAM (guest 0x80000000-0x80180000, u32 words)
-- at six frames (3 battle-idle, 3 command-menu-open) for an offline diff that
-- finds the "menu is open" word without guessing ranges.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local DUMP = { [20000]=1, [22000]=1, [24000]=1, [27500]=1, [28000]=1, [28500]=1 }
L.on_frame(L.safe(function(n)
  if n > 6000 then ffi.cast("uint16_t*", mem)[0xF7DAA / 2] = 2 end
  if not DUMP[n] then return end
  local t = {}
  for i = 0, 0x60000 - 1 do
    t[#t + 1] = string.format("%08x", w[i])
  end
  L.log(string.format("D%d %s", n, table.concat(t, " ")))
end))
