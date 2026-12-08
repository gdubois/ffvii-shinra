-- probe_wait.lua: per-chunk RAM hashes to tell flowing vs frozen battle time.
-- chg= lists chunks whose hash changed since the previous sample; tbl= is the
-- loaded module's gate table at 0xA3888 when it changes (module-load proof).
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
local prev, prevtbl = nil, nil
L.on_frame(L.safe(function(n)
  -- harness boots with no memory card: the ATB mode byte stays 0, so Wait-mode
  -- behavior never engages unless forced. Force Wait (2) during battle.
  if n > 6000 then ffi.cast("uint16_t*", mem)[0xF7DAA / 2] = 2 end
  if n < 6000 or n > 30000 or n % 60 ~= 0 then return end
  local cur = {}
  for i = 0, NCH - 1 do cur[i] = chunk(i) end
  local chg = {}
  if prev then
    for i = 0, NCH - 1 do
      if cur[i] ~= prev[i] then chg[#chg + 1] = string.format("%02x", i) end
    end
  end
  local t = {}
  for i = 0, 7 do t[#t + 1] = string.format("%08x", w[167458 + i]) end
  local tbl = table.concat(t)
  local h = ffi.cast("uint16_t*", mem)
  local w2 = ffi.cast("uint32_t*", mem)
  local mb = h[0xF3896 / 2]      -- menu word, guest 0x800F3896 (was 0x1C4B: dropped 0xF0000)
  local mode = h[0xF7DAA / 2]    -- ATB mode, guest 0x800F7DAA
  local pause = h[0xF7DE8 / 2]   -- gate hold flag, guest 0x800F7DE8 (bit0: 1 = clock frozen)
  local line = string.format("F%d chg=%s menu=%04x mode=%04x pause=%04x", n,
      table.concat(chg, ","), mb, mode, pause)
  if tbl ~= prevtbl then line = line .. " tbl=" .. tbl; prevtbl = tbl end
  if n % 600 == 0 then line = line .. " snap=" .. table.concat(cur, "") end
  L.log(line)
  prev = cur
end))
