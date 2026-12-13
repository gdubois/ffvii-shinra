-- probe_ffwd_amp_diag4.lua: record the body's $ra to find the per-frame caller.
-- Run 2 (qa_ffwd_amp) proved the dispatcher BODY (0x8003D830) runs every frame
-- (clock 0x80051568 ticks +1/frame) while the ENTRY (0x8003D828) ran once.
-- LESSON from diag4 v1: the state restore overwrites injected code AND scratch
-- a few frames after boot, so an n=2 injection is silently reverted (that is why
-- run 2 saw ent=1: the entry fired only in the pre-restore window). This version
-- injects at n>=150 (after the restore settles), re-injects if the word ever
-- reverts, and hooks the body at 0x8003D838 (move $s1,$zero - safe point: the
-- j delay slot is the body's own sw $s0, and $ra is still the caller's return
-- address there; the body saves $ra later at 0x8003D848).
-- Cave: reproduce move $s1,$zero; store $ra to 0x8004BB80; store magic 0x5A5A
-- to 0x8004BB84 (proves the cave ran); j 0x8003D840.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r32(a) return mem32[idx(a)] end

local HOOK, CAVE_ADDR = 0x8003D838, 0x8004B97C
local HOOK_WORD = 0x08012E5F              -- j 0x8004B97C
local HOOK_RETAIL = 0x00008821            -- move $s1,$zero (addu $s1,$zero,$zero)

-- 21880000 move $s1,$zero | 0580013c lui $at,0x8005 | 80bb21ac sw $ra,-0x4480($at)
-- 5a5a0334 ori $v1,$zero,0x5A5A | 84bb23ac sw $v1,-0x447C($at) | 10f60008 j 0x8003D840
local CAVE_HEX = "218800000580013c80bb21ac5a5a033484bb23ac10f6000800000000"

local CLOCK, RA_SCRATCH, MAGIC = 0x80051568, 0x8004BB80, 0x8004BB84
local END_AT = tonumber(END_AT or 900)

local injected = false

L.on_frame(L.safe(function(n)
  if n >= 150 and n <= 500 then
    local w = r32(HOOK)
    if w == HOOK_WORD then
      if not injected then
        injected = true
        L.log(string.format("HOOK present at n=%d", n))
      end
    elseif w == HOOK_RETAIL then
      for i = 1, #CAVE_HEX, 2 do
        mem[off(CAVE_ADDR) + math.floor((i - 1) / 2)] = tonumber(CAVE_HEX:sub(i, i + 1), 16)
      end
      mem32[idx(HOOK)] = HOOK_WORD
      local rb = r32(HOOK)
      if rb ~= HOOK_WORD then
        L.log(string.format("WRITE FAILED at n=%d: readback %08x (want %08x)", n, rb, HOOK_WORD))
      elseif injected then
        L.log(string.format("RE-INJECTED at n=%d (word reverted!)", n))
      else
        injected = true
        L.log(string.format("HOOK injected (ra-recorder) at n=%d, readback %08x", n, rb))
      end
    end
  end

  if n % 60 == 0 then
    L.log(string.format("S %d clock=%d ra=%08x magic=%08x", n, r32(CLOCK), r32(RA_SCRATCH), r32(MAGIC)))
  end

  if n == END_AT then
    L.finish(0)
  end
end))