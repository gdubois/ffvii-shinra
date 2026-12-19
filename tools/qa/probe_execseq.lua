-- probe_execseq.lua: per-PC exec hooks over the amplifier cave, hit-ordered
-- to a file: the sequence of hits between two 0x8004A754 (tail) hits is one
-- cave entry. on_exec is single-PC, so every cave PC gets its own hook.
local PCs = {0x8004A700, 0x8004A704, 0x8004A708, 0x8004A70C, 0x8004A710,
  0x8004A714, 0x8004A71C, 0x8004A724, 0x8004A72C, 0x8004A738, 0x8004A740,
  0x8004A754}
local f = io.open(OUT .. "execseq.txt", "w")
for _, pc in ipairs(PCs) do
  L.on_exec(pc, function()
    f:write(string.format("%08X %d\n", pc, L.frame))
    f:flush()
  end)
end