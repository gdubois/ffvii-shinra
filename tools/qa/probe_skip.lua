-- probe_skip.lua: discovery probe for the Start-skip work (#2).
-- Three jobs in one run:
--   D  windowed RAM diff around the Start press (finds the cached button word)
--   S  cheap per-frame state words: menu/mode/pause plus the three words the
--      pause gate's jal at 0x800A38B0 -> 0x800A4A80 reads (summon/animation state)
--   L  change-logged candidate regions every 4 frames: per-entity struct (limit
--      gauge hunt) and the animation-state words near the summon check
-- PRESS is set with --var (frame the route presses Start).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local hw = ffi.cast("uint16_t*", mem)
local by = ffi.cast("uint8_t*", mem)
local function wi(a) return (a - 0x80000000) / 4 end
local function hi(a) return (a - 0x80000000) / 2 end

local PRESS = PRESS or 28000
local DLO, DHI = PRESS - 60, PRESS + 60
local R0, R1 = 0x80080000, 0x80180000
local nch = {}          -- int keys: window diff history
local nreg = {}         -- "r<addr>" keys: region change history
local filled = false

L.on_frame(L.safe(function(n)
  if n < 24000 or n > 33000 then return end
  L.log(string.format("S %d menu=%04x mode=%04x pause=%04x sumA=%02x sumW=%04x sumB=%02x",
    n, hw[hi(0x800F3896)], hw[hi(0x800F7DAA)], hw[hi(0x800F7DE8)],
    by[wi(0x80163C7C)], hw[hi(0x800F9DA4)], by[wi(0x800FAFDC)]))
  if n >= DLO and n <= DHI and (n - DLO) % 4 == 0 then
    local base, last = wi(R0), wi(R1 - 4)
    for k = base, last do
      local cur = w[k]
      if not filled then
        nch[k] = cur
      elseif cur ~= nch[k] then
        L.log(string.format("D %d %08x %08x %08x", n, 0x80000000 + k * 4, nch[k], cur))
        nch[k] = cur
      end
    end
    filled = true
  end
  if n % 4 == 0 then
    for _, rng in ipairs({ {0x800F5E00, 0x800F6000}, {0x800F9D80, 0x800FA000}, {0x800FAF80, 0x800FB000} }) do
      for a = rng[1], rng[2] - 4, 4 do
        local cur = w[wi(a)]
        local key = "r" .. a
        local old = nreg[key]
        if old and old ~= cur then
          L.log(string.format("L %d %08x %08x %08x", n, a, old, cur))
        end
        nreg[key] = cur
      end
    end
  end
end))
