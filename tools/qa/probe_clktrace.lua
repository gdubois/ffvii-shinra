-- probe_clktrace.lua: who writes/reads the cutscene clock 0x80051568 per frame?
-- The store census came back empty because JIT cannot hold watchpoints inside an
-- episode (handoff); the interpreter traces the opening battle clean and fast
-- enough (144 s per run, 2026-12-18). First attempt logged per hit and the
-- battle-start busy-wait reader (2000 hits/frame at f17000) burned the cap
-- before the episode; this version logs every write hit (pc + frame, capped) and
-- one aggregated read line per frame (distinct pcs only), so episode-frame
-- density cannot exhaust the log.
local CLK = 0x80051568
local STATE, EMODE = 0x80095DD4, 0x8009C560
local GATE = tonumber(GATE or 17000)  -- battle frames only; credits burst is noise
local whits, rseen, rframe = 0, nil, -1
-- gate-word snapshot at the store instant: the cave's episode guard reads these
-- mid-frame; a frame-boundary read (probe_clock) can disagree with mid-frame
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return tonumber(a) - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local wframe = -1
local function flush_reads()
  if rframe < 0 then return end
  local pcs = {}
  for pc in pairs(rseen) do pcs[#pcs + 1] = pc end
  table.sort(pcs)
  L.log(string.format("R f%d n=%d %s", rframe, #pcs,
    table.concat(pcs, ",")))
  rseen, rframe = nil, -1
end
local function note(kind)
  if L.frame < GATE then return end
  if kind == "W" then
    whits = whits + 1
    if L.frame ~= wframe then
      wframe = L.frame
      L.log(string.format("W f%d pc=%08X st=%04X em=%04X", L.frame,
        PCSX.getRegisters().pc, r16(STATE), r16(EMODE)))
    end
    if whits <= 5000 then
      L.log(string.format("W f%d pc=%08X", L.frame, PCSX.getRegisters().pc))
    elseif whits == 5001 then
      L.log("WCAP 5000")
    end
  else
    if rframe ~= L.frame then
      flush_reads()
      rframe, rseen = L.frame, {}
    end
    local pc = string.format("%08X", PCSX.getRegisters().pc)
    rseen[pc] = true
  end
end
L.on_write(CLK, CLK, function() note("W") end)
L.on_write(STATE, STATE, function()
  if L.frame >= GATE and L.frame < GATE + 400 then
    L.log(string.format("S f%d pc=%08X", L.frame, PCSX.getRegisters().pc))
  end
end)
L.on_read(CLK, CLK, function() note("R") end)
L.on_frame(function() flush_reads() end)