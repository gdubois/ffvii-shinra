-- probe_pokeamp.lua: on a hook-free build, add K to the cutscene clock every
-- frame while the episode state word reads 2 (net step 1+K): does the
-- episode still terminate, and how many frames does it take? Distinguishes
-- delta/threshold pacing (terminates ~K times faster) from equality/slot
-- gating (hangs, like the in-patch +4 store).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return tonumber(a) - 0x80000000 end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w32(a, v)
  local o = off(a)
  mem[o] = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216)
end
local CLK, STATE = 0x80051568, 0x80095DD4
local K = tonumber(_G.FFWD_POKE_K) or 3
local start, last = 0, nil
L.on_frame(function(n)
  if r16(STATE) == 2 then
    if start == 0 then start = n end
    local c = r32(CLK)
    w32(CLK, c + K)
    L.log(string.format("P f%d clk=%08X", n, r32(CLK)))
    last = r32(CLK)
  elseif last ~= nil then
    L.log(string.format("P f%d EPISODE END clk=%08X frames_in_ep=%d", n, r32(CLK), n - start))
    last, start = nil, 0
  end
end)