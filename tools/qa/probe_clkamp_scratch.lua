-- probe_clkamp_scratch.lua: the hooked dispatcher is dead code and main RAM holds
-- no copy of it, so the +1/frame clock writer likely lives in the scratchpad
-- (0x1F800000), where games install Vblank/IRQ handlers. Scan the scratchpad
-- window for any instruction form that can store the clock word 0x80051568:
-- imm 0x1568 (base 0x80050000), imm 0x568 (base 0x80051000), or the dispatcher's
-- base-setup byte pair; log hits with their bytes.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())

local function rd32(o)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

L.on_frame(L.safe(function(n)
  if n ~= 3600 then return end
  -- scratchpad window: 0x1F800000 is not in main RAM; read it through the
  -- emulator's memory read helper instead
  local ok, err = pcall(function()
    for o = 0, 0x1000 - 4, 4 do
      local w = PCSX.readMemory and PCSX.readMemory(0x1F800000 + o, 4) or nil
      if w == nil then return end
      local op = w >> 26
      local imm = w & 0xFFFF
      if imm == 0x1568 or imm == 0x568 or op == 0x0F and ((w >> 16) & 0xFFFF) == 0x8005 then
        L.log(string.format("SP %08x word=%08x", 0x1F800000 + o, w))
      end
    end
  end)
  if not ok then L.log(string.format("SPERR %s", err)) end
end))