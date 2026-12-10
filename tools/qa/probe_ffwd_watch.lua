-- probe_ffwd_watch.lua -- with emu.py --debugger (interpreter): watch every write to
-- the battle clock word 0x800F7DB4 and log the writer's PC, to find the live tick
-- when the hooked copy at 0x800A38FC turns out to be dead code. Run from a battle
-- state (--state-in work/qa_states/d3_battle.state) so the watchpoint fires at once.
local hits = 0
L.on_write(0x800F7DB4, 0x800F7DB5, function()
  hits = hits + 1
  local pc = L.pc()
  seen[pc] = (seen[pc] or 0) + 1
  if hits <= 12 then L.log(string.format("W %d pc=%08X", hits, pc)) end
  if hits == 12 then
    local line = ""
    for p, n in pairs(seen) do line = line .. string.format("%08X:%d ", p, n) end
    L.log("SUMMARY " .. line)
    L.finish(0)
  end
end)
L.on_frame(function()
  if L.frame == 1 then L.log(string.format("F 1 pc=%08X clk=%04X", L.pc(), 0)) end
end)