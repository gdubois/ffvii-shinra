-- probe_ffwd_amp_diag3.lua: PASSTHROUGH-cave diagnostic on the full amp route.
-- qa_ffwd_amp run 2 injected the full cave (SIO dance) and the route's pad input
-- stopped registering after ~f2724, before any episode. This run swaps in a
-- passthrough cave (bump D_ENT, reload the clock, j body - NO SIO transaction)
-- to separate two hypotheses:
--   H1: the cave's SIO dance desyncs the game's pad driver -> input survives here.
--   H2: the entry jump itself breaks the dispatcher call -> input still dies here.
-- Also logs per-frame D_ENT transitions, MENU transitions, pad words and the
-- dispatcher clock, to see whether the dispatcher entry fires per-frame during a
-- LIVE episode (phase 6 says the cadence is the frame loop's; run 2 never reached
-- an episode, so that was never observed).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a) return mem32[idx(a)] end

local HOOK, DELAY, CAVE_ADDR = 0x8003D828, 0x8003D82C, 0x8004B97C
local HOOK_WORD = 0x08012E5F
local HOOK_RETAIL, DELAY_RETAIL = 0x3C028005, 0x8C421568

-- Passthrough cave: lui/ori $at=0x8004BB80 (D_ENT); lw/addiu/sw $v1; lui/lw $v0
-- = clock; nop; j 0x8003D830 (body). 9 words, little-endian.
local CAVE_HEX = "0480043c80bb84340000218c01002124000021ac0580023c6815428c000000000cf60008"

local PADW = {0x8009AC5C, 0x8009AC60, 0x8009AC6C, 0x8009AC70}
local MENU, CLOCK, D_ENT = 0x800F3896, 0x80051568, 0x8004BB80
local END_AT = tonumber(END_AT or 6300)

local injected = false
local lastent, lastmenu = nil, nil

L.on_frame(L.safe(function(n)
  if not injected and n <= 300 then
    local w, d = r32(HOOK), r32(DELAY)
    if w == HOOK_WORD then
      injected = true
      L.log(string.format("HOOK present at n=%d", n))
    elseif w == HOOK_RETAIL and d == DELAY_RETAIL then
      for i = 1, #CAVE_HEX, 2 do
        mem[off(CAVE_ADDR) + math.floor((i - 1) / 2)] = tonumber(CAVE_HEX:sub(i, i + 1), 16)
      end
      mem32[idx(HOOK)] = HOOK_WORD
      injected = true
      L.log(string.format("HOOK injected (passthrough) at n=%d", n))
    end
  end

  local e = r32(D_ENT)
  if lastent ~= nil and e ~= lastent then
    L.log(string.format("ENT %d -> %d at n=%d", lastent, e, n))
  end
  lastent = e

  local m = r16(MENU)
  if lastmenu ~= nil and m ~= lastmenu then
    L.log(string.format("MENU %d %04x -> %04x (ent=%d)", n, lastmenu, m, e))
  end
  lastmenu = m

  if n % 120 == 0 then
    L.log(string.format("S %d menu=%04x clock=%d ent=%d", n, m, r32(CLOCK), e))
  end
  if n % 240 == 0 then
    L.log(string.format("P %d %08x %08x %08x %08x", n,
      r32(PADW[1]), r32(PADW[2]), r32(PADW[3]), r32(PADW[4])))
  end

  if n == END_AT then
    L.finish(0)
  end
end))