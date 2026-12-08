-- probe_menu.lua: dump candidate RAM halfwords every 60 frames so an idle-vs-
-- menu-open offline diff can find the word that says "command menu is open".
-- Ranges (guest, minus 0x80000000): 0xF3880-0xF38C0 (menu word region),
-- 0xF7D80-0xF7E00 (ATB region), 0x62D60-0x62DC0 (menu-module region).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local h = ffi.cast("uint16_t*", mem)
local RANGES = {
  { 0xF3880, 0xF38C0 },
  { 0xF7D80, 0xF7E00 },
  { 0x62D60, 0x62DC0 },
}
L.on_frame(L.safe(function(n)
  if n > 6000 then h[0xF7DAA / 2] = 2 end
  if n < 6000 or n > 30000 or n % 60 ~= 0 then return end
  for _, r in ipairs(RANGES) do
    local parts = {}
    for a = r[1], r[2] - 2, 2 do
      parts[#parts + 1] = string.format("%04x", h[a / 2])
    end
    L.log(string.format("F%d %05x %s", n, r[1], table.concat(parts)))
  end
end))