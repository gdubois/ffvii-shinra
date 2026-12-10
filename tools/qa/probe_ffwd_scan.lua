-- probe_ffwd_scan.lua -- find every loaded copy of the battle tick in RAM: scan for
-- the accumulator store word (sw r2, 0x39e4(r1) = 0xAC2239E4), the speed load
-- (lhu r3, 0x7da6(r3) = 0x94637DA6), a data word equal to the tick entry 0x800A3828
-- or the dead variant 0x800A38FC, and the clock store (0xA4247DB4). Prints each hit
-- with its address once, at the first battle frame past 20640.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local hw32 = ffi.cast("uint32_t*", mem)
local ACC_STORE = 0xAC2239E4
local SPEED_LOAD = 0x94637DA6
local CLK_STORE = 0xA4247DB4
local TICK_PTR = 0x800A3828
local DEAD_PTR = 0x800A38FC
local done = false
L.on_frame(function()
  if done or L.frame < 20640 then return end
  done = true
  local n = 0
  for off = 0, 0x200000 - 4, 4 do
    local w = hw32[math.floor(off / 4)]
    if w == ACC_STORE or w == SPEED_LOAD or w == CLK_STORE or w == TICK_PTR or w == DEAD_PTR then
      L.log(string.format("HIT %08X %08X", 0x80000000 + off, w))
      n = n + 1
      if n > 60 then L.log("TRUNCATED"); break end
    end
  end
  L.log(string.format("SCAN DONE frame=%d hits=%d", L.frame, n))
  L.finish(0)
end)