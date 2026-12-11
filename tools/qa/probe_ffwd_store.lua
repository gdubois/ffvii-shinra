-- probe_ffwd_store.lua -- hook the acc store itself (0x800A3864, the only immediate-form
-- store of the battle clock 0x800F39E4 in RAM). If the per-frame writer runs this store,
-- D_ENT scales with the chord and this is the hook site edit 5 needs. Cave tail .exec
-- retargeted: redo the store, resume at 0x3868 via j 0x386C (the jal's delay slot already
-- ran 0x3868 once, so continuation is 0x386C).
local ffi = require("ffi")
local hw32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function poke(a, w) hw32[math.floor((a - 0x80000000) / 4)] = w end
local JAL = 0x0C000000 | 0x03454B  -- jal 0x800D152C
L.on_frame(function()
  if L.frame == 20640 then
    poke(0x800A3864, JAL)
    poke(0x800D15C0, 0xAC2239E4)  -- .exec redo: sw r2?,... acc store word
    poke(0x800D15C4, 0x00000000)
    poke(0x800D15C8, 0x08028E1B)  -- j 0x800A386C
    L.log(string.format("POKE site=%08X", hw32[math.floor((0x800A3864 - 0x80000000) / 4)]))
  end
  if L.frame % 60 == 0 and L.frame >= 20640 then
    local acc = hw32[math.floor((0x800F39E4 - 0x80000000) / 4)]
    L.log(string.format("F %d acc=%08X ent=%d pump=%d dep=%d", L.frame, acc,
      hw32[math.floor((0x800D1634 - 0x80000000) / 4)],
      hw32[math.floor((0x800D1638 - 0x80000000) / 4)],
      hw32[math.floor((0x800D162C - 0x80000000) / 4)]))
  end
  if L.frame > 21200 then L.finish(0) end
end)
