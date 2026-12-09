-- probe_skip2.lua: surgical probe for the skip work (#2).
-- Logs, during the battle:
--   S  per-frame state words + PC (finds the battle update loop)
--   W  every write to: the pause word 0x800F7DE8, the menu word 0x800F3896,
--      the action-queue table 0x8016378C-0x801637F0, entity cluster A
--      0x800965F8-0x80096700 and cluster B 0x800F50B0-0x800F50C0 - each with
--      the writing PC, so the animation/queue drivers can be disassembled
--   D  windowed RAM diff around the route's Start press (button-word hunt)
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local w = ffi.cast("uint32_t*", mem)
local hw = ffi.cast("uint16_t*", mem)
local by = ffi.cast("uint8_t*", mem)
local function wi(a) return (a - 0x80000000) / 4 end
local function hi(a) return (a - 0x80000000) / 2 end

local PRESS = PRESS or 24200
local DLO, DHI = PRESS - 60, PRESS + 60
local R0, R1 = 0x80080000, 0x80180000
local nch = {}
local filled = false

local function whook(name)
  return L.safe(function(addr, width, cause)
    L.log(string.format("W %s f%d %08x pc=%08x w=%d", name, L.frame, addr, PCSX.getRegisters().pc, width))
  end)
end

L.on_write(0x800F7DE8, 0x800F7DE9, whook("pause"))
L.on_write(0x800F3896, 0x800F3897, whook("menu"))
L.on_write(0x8016378C, 0x801637F0, whook("queue"))
L.on_write(0x800965F8, 0x80096700, whook("entA"))
L.on_write(0x800F50B0, 0x800F50C0, whook("entB"))

L.on_frame(L.safe(function(n)
  if n < 24000 or n > 24900 then return end
  L.log(string.format("S %d menu=%04x mode=%04x pause=%04x pc=%08x",
    n, hw[hi(0x800F3896)], hw[hi(0x800F7DAA)], hw[hi(0x800F7DE8)],
    PCSX.getRegisters().pc))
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
end))
