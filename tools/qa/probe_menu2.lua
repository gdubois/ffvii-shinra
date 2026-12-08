-- probe_menu2.lua: wide RAM dump every 60 frames; idle-vs-menu-open diff finds
-- the "command menu is open" word. Ranges (guest minus 0x80000000):
-- 0x62C00-0x62E00, 0xF3800-0xF3900, 0xF5BA0-0xF5CA0, 0x163740-0x1637C0,
-- 0x152400-0x152480, 0xF7C00-0xF7D80.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local h = ffi.cast("uint16_t*", mem)
local RANGES = {
  { 0x62C00, 0x62E00 },
  { 0xF3800, 0xF3900 },
  { 0xF5BA0, 0xF5CA0 },
  { 0x163740, 0x1637C0 },
  { 0x152400, 0x152480 },
  { 0xF7C00, 0xF7D80 },
}
L.on_frame(L.safe(function(n)
  if n > 6000 then h[0xF7DAA / 2] = 2 end
  if n < 6000 or n > 30000 or n % 60 ~= 0 then return end
  for _, r in ipairs(RANGES) do
    local parts = {}
    for a = r[1], r[2] - 2, 2 do
      parts[#parts + 1] = string.format("%04x", h[a / 2])
    end
    L.log(string.format("F%d %06x %s", n, r[1], table.concat(parts, " ")))
  end
end))