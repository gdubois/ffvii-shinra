-- probe_waitdefault.lua: wait-by-default ground truth (v1.6.1).
-- Like probe_wait.lua but NEVER touches the mode word: a fresh boot leaves it 0
-- (unset), which is exactly what the wait-by-default gates must handle. Logs the
-- menu/mode/pause words plus per-chunk RAM hashes every 60 frames, so the log
-- shows mode=0 with the pause flag engaging while the menu is open and the
-- battle RAM frozen (chg= empty) for the whole hold.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local NCH, CHW = 24, 8192
local function chunk(i)
  local h = 2166136261
  local base = i * CHW
  for k = 0, CHW - 1 do
    h = h ~ w[base + k]
    h = (h * 16777619) % 4294967296
  end
  return string.format("%08x", h)
end
local prev, seen_menu = nil, false
L.on_frame(L.safe(function(n)
  if n < 6000 or n > 30000 or n % 60 ~= 0 then return end
  local h = ffi.cast("uint16_t*", mem)
  local mb = h[0xF3896 / 2]      -- menu word, guest 0x800F3896
  local mode = h[0xF7DAA / 2]    -- ATB mode, guest 0x800F7DAA
  local pause = h[0xF7DE8 / 2]   -- gate hold flag, guest 0x800F7DE8 (bit0: 1 = clock frozen)
  if not seen_menu and mb ~= 0 then
    seen_menu = true
    L.log(string.format("FIRST-MENU F%d mode=%04x (must be 0: unset, never forced)", n, mode))
  end
  local cur = {}
  for i = 0, NCH - 1 do cur[i] = chunk(i) end
  local chg = {}
  if prev then
    for i = 0, NCH - 1 do
      if cur[i] ~= prev[i] then chg[#chg + 1] = string.format("%02x", i) end
    end
  end
  L.log(string.format("F%d chg=%s menu=%04x mode=%04x pause=%04x", n,
      table.concat(chg, ","), mb, mode, pause))
  prev = cur
end))