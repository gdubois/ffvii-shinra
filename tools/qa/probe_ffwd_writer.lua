-- probe_ffwd_writer.lua -- names the writers of the four per-frame counters the wide
-- RAM diff (qa_ffwd_clock, probe_ffwd_clock.lua) found active during the limit episode:
--   0x800F1998  +1/frame, battle-scene lifetime (stops when the battle ends)
--   0x800F39E8  +1/4 frames, same lifetime
--   0x80062D18  +1/frame, global (runs after victory too)
--   0x800F39E4  +91/frame, the tick accumulator (known store 0x800A3864; watch for others)
-- Needs emu.py --debugger (interpreter). Run from a mid-battle state so every watchpoint
-- fires at once; the summary names the writing PCs so the hook design (open item #2) can
-- disassemble them and pick the counter the display driver consumes.
local C = {
  { name = "scene1", addr = 0x800F1998 },
  { name = "scene4", addr = 0x800F39E8 },
  { name = "global", addr = 0x80062D18 },
  { name = "acc",    addr = 0x800F39E4 },
}
local STOP = tonumber(STOP or 400)
for _, c in ipairs(C) do
  c.hits, c.seen = 0, {}
  L.on_write(c.addr, c.addr + 3, L.safe(function(addr, a2, a3)
    c.hits = c.hits + 1
    local pc = L.pc()
    c.seen[pc] = (c.seen[pc] or 0) + 1
    if c.hits <= 3 then
      L.log(string.format("H %s addr=%s frame=%d pc=%08X args=%s,%s",
        c.name, tostring(addr), L.frame, pc, tostring(a2), tostring(a3)))
    end
  end))
end
L.on_frame(L.safe(function(n)
  if n == STOP then
    for _, c in ipairs(C) do
      local line = ""
      for p, cnt in pairs(c.seen) do line = line .. string.format("%08X:%d ", p, cnt) end
      L.log(string.format("SUMMARY %s hits=%d %s", c.name, c.hits, line))
    end
    L.finish(0)
  end
end))