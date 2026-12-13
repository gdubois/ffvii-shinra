-- probe_ffwd_amp_diag8.lua: write-breakpoint on the clock (0x80051568) reading
-- the full register file at the write. No cave, no injection, no corruption -
-- the emulator reports the writer's context directly. Needs --debugger.
local n = 0
local function dump_regs(tag)
  local r = PCSX.getRegisters()
  local parts = {}
  for _, k in ipairs({"pc", "ra", "v0", "v1", "at", "sp", "s0", "s1", "a0", "a1", "t0", "t1"}) do
    parts[#parts + 1] = string.format("%s=%08x", k, r[k] or 0)
  end
  L.log(string.format("%s %s", tag, table.concat(parts, " ")))
end
L.on_write(0x80051568, 0x80051568, function(addr, width, cause)
  n = n + 1
  if n <= 30 or n % 600 == 0 then
    dump_regs(string.format("W #%d", n))
  end
end)
L.on_frame(function(f)
  if f % 120 == 0 then L.log(string.format("S %d writes=%d", f, n)) end
  if f == (END_AT or 400) then L.finish(0) end
end)
