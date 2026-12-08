-- probe_menu3.lua: dump the menu module's hot RAM words (0x801099E4 etc.),
-- for the idle-vs-menu-open diff.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local h = ffi.cast("uint16_t*", mem)
local RANGES = {
  { 0x63880, 0x638C0 },
  { 0x103880, 0x1038C0 },
  { 0x1099C0, 0x109A00 },
  { 0x151840, 0x151880 },
  { 0xF57C0, 0xF57E0 },
  { 0x150000, 0x150040 },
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
