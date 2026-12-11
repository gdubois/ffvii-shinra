-- probe_ffwd_watch.lua -- with emu.py --debugger (interpreter): watch every write to the
-- LIVE battle clock word 0x800F39E4 (the one that advances ~91/frame in battle; the
-- 0x800F7DB4 copy belongs to the dead tick variant) and log the writer's PC, to name the
-- per-frame tick the L1+R1 hook (open item #2) must reach. Run from a battle state
-- (--state-in work/qa_states/d3_battle.state) so the watchpoint fires at once.
local seen = {}
local hits = 0
L.on_write(0x800F39E4, 0x800F39E7, function()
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
  if L.frame == 1 then L.log("F 1 state loaded") end
  if L.frame == 600 and hits == 0 then
    L.log("NO WRITES in 600 frames: state is not mid-battle, or the clock is frozen")
    L.finish(0)
  end
end)
