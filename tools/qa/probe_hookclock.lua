-- probe_hookclock.lua: runtime liveness check for the ffwd hook's injection point.
-- The hook (tools/ffwd_skip.py) replaces the beat dispatcher's clock store
-- `sw $v0, 0x1568($at)` at 0x8003D854 with `j 0x8004B97C`. That store writes the
-- cutscene clock word 0x80051568. The RE record calls the dispatcher a "free-running
-- counter decoupled from animation", so the clock should advance ~+1/frame from init.
-- This probe only OBSERVES (no pokes, no injection): it samples the clock word and the
-- beat-machine state 0x80095DD4 and counts how many frames the clock moved. A moving
-- clock proves the dispatcher - and therefore the hook entry on its store - is live;
-- a state that leaves 0 proves a beat episode is running (the cave's amplify gate).
-- Run against a disc with the hook baked in; no state-in required.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r32(a) return mem32[idx(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end

local CLOCK, STATE = 0x80051568, 0x80095DD4
local prev_clock, prev_state = nil, nil
local moves, state_hits = 0, 0

L.on_frame(L.safe(function(n)
  local c, s = r32(CLOCK), r16(STATE)
  if prev_clock ~= nil and c ~= prev_clock then moves = moves + 1 end
  if prev_state ~= nil and s ~= prev_state and s ~= 0 then state_hits = state_hits + 1 end
  if n % 120 == 0 then
    L.log(string.format("f%d clock=%d state=%d clock_moves=%d state_changes=%d",
      n, c, s, moves, state_hits))
  end
  prev_clock, prev_state = c, s
end))

L.log("probe_hookclock: watching clock 0x80051568 / state 0x80095DD4")