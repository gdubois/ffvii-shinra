-- probe_ffwd_amp_diag6.lua: hook the CLOCK STORE itself (0x8003D854) to capture
-- the per-frame caller ($ra) and stored value ($v0).
-- Why: the hook at 0x8003D838 (body entry region) NEVER fires even though the
-- clock ticks +1/frame -> the per-frame path enters the dispatcher chain
-- MID-BODY (table at 0x8004F5BC-C4 jal's into 0x8003D83C/0x8003D850), skipping
-- 0x8003D838. Execution must still pass through the store at 0x8003D854, so
-- hooking THE STORE catches it whatever the entry point is.
-- Cave is behavior-preserving: save $ra + $v0 to scratch, re-execute the exact
-- store (rebuilding $at in case the entry skipped 0x8003D850), then j back to
-- 0x8003D858. Injection delayed to n>=150 (state restore reverts early writes).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r32(a) return mem32[idx(a)] end

local HOOK = 0x8003D854            -- sw $v0,0x1568($at)  (the clock store)
local HOOK_RETAIL = 0xAC221568
local HOOK_WORD = 0x08012E5F       -- j 0x8004B97C
local CAVE_ADDR = 0x8004B97C
local RA_SCRATCH, V0_SCRATCH = 0x8004BB80, 0x8004BB84
local CLOCK = 0x80051568
local CAVE_HEX = "0580013c80bb21ac84bb22ac0580013c681522ac16f6000800000000"
--   w0: lui $at,0x8005
--   w1: sw $ra,-0x4480($at)   -> 0x8004BB80
--   w2: sw $v0,-0x447C($at)   -> 0x8004BB84
--   w3: lui $at,0x8005        (rebuild $at; entry may have skipped 0x8003D850)
--   w4: sw $v0,0x1568($at)    (the original store, re-executed)
--   w5: j 0x8003D858
--   w6: nop

local injected = false
L.on_frame(function(n)
  if n >= 150 and n <= 400 then
    local w = r32(HOOK)
    if w == HOOK_WORD then
      -- already hooked
    elseif w == HOOK_RETAIL then
      for i = 1, #CAVE_HEX, 2 do
        mem[off(CAVE_ADDR) + math.floor((i - 1) / 2)] = tonumber(CAVE_HEX:sub(i, i + 1), 16)
      end
      mem32[idx(HOOK)] = HOOK_WORD
      local rb = r32(HOOK)
      if rb ~= HOOK_WORD then
        L.log(string.format("WRITE FAILED at n=%d: readback %08x", n, rb))
      elseif injected then
        L.log(string.format("RE-INJECTED at n=%d", n))
      else
        injected = true
        L.log(string.format("STORE-HOOK injected at n=%d (readback %08x)", n, rb))
      end
    end
  end

  if n % 60 == 0 then
    L.log(string.format("S %d clock=%d ra=%08x v0=%08x", n, r32(CLOCK), r32(RA_SCRATCH), r32(V0_SCRATCH)))
  end

  if n == (END_AT or 600) then
    L.finish(0)
  end
end)
