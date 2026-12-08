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
  if n < 6000 or n > 26000 or n % 60 ~= 0 then return end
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
  local line = string.format("F%d chg=%s", n, table.concat(chg, ","))
  if tbl ~= prevtbl then line = line .. " tbl=" .. tbl; prevtbl = tbl end
  if n % 600 == 0 then line = line .. " snap=" .. table.concat(cur, "") end
  L.log(line)
  prev = cur
end))
