-- probe_ffwd_anim.lua -- names the writer of the cutscene ANIMATION state, the word the
-- entity stepper updates every rendered frame during a limit/summon episode. The wide RAM
-- diff (qa_ffwd_clock) found the battle entity array at 0x80096600 (stride 0x108); +0x5c is
-- the 2x16-bit position word that ramps during the cutscene (E0 @ 0x8009665c, E1 @ 0x80096764).
-- The tick accumulator pump (qa_ffwd_u) desynced the battle, so the revival mechanism must
-- advance this stepper's clock instead. This probe captures the stepper's PC so the hook can
-- disassemble it and see which clock (scene1 0x800F1998 / scene4 0x800F39E8 / global
-- 0x80062D18 / a private counter) it consumes.
-- Needs emu.py --debugger (interpreter). Run from d3_battle.state (mid-battle) so the
-- watchpoints fire at once; escalate to the limit recipe if the entity is frozen at idle.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r32(a) local o = off(a) return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216 end

local W = {
  { name = "E0pos", addr = 0x8009665c },  -- entity0 +0x5c (2x16 position)
  { name = "E1pos", addr = 0x80096764 },  -- entity1 +0x5c
}
local STOP = tonumber(STOP or 250)
local DETAIL = tonumber(DETAIL or 24)   -- detailed hits before switching to histogram-only

for _, c in ipairs(W) do
  c.hits, c.seen, c.detail = 0, {}, 0
  L.on_write(c.addr, c.addr + 3, L.safe(function(addr, a2, a3)
    c.hits = c.hits + 1
    local pc = L.pc()
    c.seen[pc] = (c.seen[pc] or 0) + 1
    if c.detail < DETAIL then
      c.detail = c.detail + 1
      L.log(string.format("H %s addr=%s frame=%d pc=%08X val=%08x",
        c.name, tostring(addr), L.frame, pc, r32(c.addr)))
    end
  end))
end

L.on_frame(L.safe(function(n)
  if n <= 6 or n == 60 or n == 120 then
    L.log(string.format("R %d E0pos=%08x E1pos=%08x", n, r32(0x8009665c), r32(0x80096764)))
  end
  if n == STOP then
    for _, c in ipairs(W) do
      local line = ""
      for p, cnt in pairs(c.seen) do line = line .. string.format("%08X:%d ", p, cnt) end
      L.log(string.format("SUMMARY %s hits=%d %s", c.name, c.hits, line))
    end
    L.finish(0)
  end
end))
