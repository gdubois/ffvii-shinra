-- probe_ffwd_gate.lua -- is 0x800A3840 (the accumulate gate) on the per-frame path?
-- Poke jal->cave over the bne; cave tail .exec retargeted to redo the bne and resume
-- at 0x3844. If ent/pump/dacc scale while the chord is held, the site is per-frame.
local ffi = require("ffi")
local hw32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local CAVE = 0x800D152C
local function hw32_at(a) return hw32[math.floor((a - 0x80000000) / 4)] end
local function poke(a, w) hw32[math.floor((a - 0x80000000) / 4)] = w end
local JAL = 0x0C000000 | (0x03454B)  -- jal 0x800D152C
L.on_frame(function()
  if L.frame == 20640 then
    poke(0x800A3840, JAL)
    poke(0x800D15C0, 0x14620009)  -- .exec redo: bne r3,r2,+0x24
    poke(0x800D15C4, 0x00000000)
    poke(0x800D15C8, 0x08028E11)  -- j 0x800A3844
    L.log(string.format("POKE site=%08X", hw32_at(0x800A3840)))
  end
  if L.frame % 60 == 0 and L.frame >= 20640 then
    local acc = hw32_at(0x800F39E4)
    L.log(string.format("F %d acc=%08X ent=%d pump=%d dep=%d", L.frame, acc,
      hw32_at(0x800D1634), hw32_at(0x800D1638), hw32_at(0x800D162C)))
  end
  if L.frame > 21200 then L.finish(0) end
end)
