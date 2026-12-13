-- probe_ffwd_amp_diag9.lua: 2-word hook on the clock store, fixed cave.
-- diag6i taught us two things: (1) w1 encoded sw $at instead of sw $ra (rt=1);
-- (2) a j-hook at 0x8003D854 makes 0x8003D858 (lui $v0,0x8005) run as the
-- delay slot, clobbering $v0 BEFORE the cave reads it -- and the cave then
-- re-stored the clobbered value, freezing the clock at 0x80050000.
-- Fix: hook 0x8003D850-0x8003D854 as [j cave, nop] so the delay slot is our
-- nop and $v0 is intact at the cave. The cave saves $ra (rt=31 now!), $v0,
-- $v1, $sp, $s0, $s1, $a0, $a1, rebuilds $at, re-executes the store with the
-- TRUE $v0 (clock keeps ticking), and jumps back to 0x8003D858.
-- Needs --debugger (interpreter; no dynarec cache to defeat).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r32(a) return mem32[idx(a)] end

local HOOK0, HOOK1 = 0x8003D850, 0x8003D854
local RETAIL0, RETAIL1 = 0x3C018005, 0xAC221568   -- lui $at,0x8005 / sw $v0,0x1568($at)
local HOOKW0 = 0x08012E5F                          -- j 0x8004B97C
local CAVE = 0x8004B97C
local SCRATCH = 0x8004BB80                         -- 8 words: ra v0 v1 sp s0 s1 a0 a1
local CLOCK = 0x80051568
local CAVE_HEX = "0580013c" .. -- lui $at,0x8005
                 "80bb3fac" .. -- sw $ra,-0x4480($at)   (rt=31!)
                 "84bb22ac" .. -- sw $v0,-0x447C($at)
                 "88bb23ac" .. -- sw $v1,-0x4478($at)
                 "8cbb3dac" .. -- sw $sp,-0x4474($at)
                 "90bb30ac" .. -- sw $s0,-0x4470($at)
                 "94bb31ac" .. -- sw $s1,-0x446C($at)
                 "98bb24ac" .. -- sw $a0,-0x4468($at)
                 "9cbb25ac" .. -- sw $a1,-0x4464($at)
                 "0580013c" .. -- lui $at,0x8005 (rebuild)
                 "681522ac" .. -- sw $v0,0x1568($at) (the real store)
                 "16f60008" .. -- j 0x8003D858
                 "00000000"       -- nop (delay slot)

local injected = false
local prev = {}
L.on_frame(function(n)
  if n == 150 then
    local z = true
    for i = 0, 7 do if r32(SCRATCH + 4 * i) ~= 0 then z = false end end
    L.log(string.format("scratch pre-injection all-zero: %s", tostring(z)))
  end
  if n >= 150 and n <= 350 then
    if r32(HOOK0) == HOOKW0 and r32(HOOK1) == 0 then
      -- hooked
    elseif r32(HOOK0) == RETAIL0 and r32(HOOK1) == RETAIL1 then
      for i = 1, #CAVE_HEX, 2 do
        mem[off(CAVE) + math.floor((i - 1) / 2)] = tonumber(CAVE_HEX:sub(i, i + 1), 16)
      end
      mem32[idx(HOOK0)] = HOOKW0
      mem32[idx(HOOK1)] = 0
      if r32(HOOK0) == HOOKW0 and r32(HOOK1) == 0 then
        if injected then L.log(string.format("RE-INJECTED at n=%d", n))
        else L.log(string.format("HOOK injected at n=%d", n)); injected = true end
      else
        L.log(string.format("WRITE FAILED at n=%d: %08x %08x", n, r32(HOOK0), r32(HOOK1)))
      end
    else
      L.log(string.format("UNEXPECTED hook-site words at n=%d: %08x %08x", n, r32(HOOK0), r32(HOOK1)))
    end
  end

  if injected and n >= 150 and n <= 240 then
    local cur = {}
    for i = 0, 7 do cur[i] = r32(SCRATCH + 4 * i) end
    local changed = false
    for i = 0, 7 do if cur[i] ~= (prev[i] or -1) then changed = true end end
    if changed then
      L.log(string.format("F %d clock=%d ra=%08x v0=%08x v1=%08x sp=%08x s0=%08x s1=%08x a0=%08x a1=%08x",
        n, r32(CLOCK), cur[0], cur[1], cur[2], cur[3], cur[4], cur[5], cur[6], cur[7]))
      prev = cur
    end
  end
  if n % 60 == 0 then
    L.log(string.format("S %d clock=%d ra=%08x v0=%08x", n, r32(CLOCK), r32(SCRATCH), r32(SCRATCH + 4)))
  end
  if n == (END_AT or 400) then L.finish(0) end
end)
