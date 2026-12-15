-- Is the edit-7 cave racing the game's pad read, and is its code region live?
--   emu.py ... --debugger --script probes/probe_cavesio.lua [--var BUCKET=64]
-- One line per BUCKET frames: SIO0 write counts split by PC (cave range vs
-- everywhere else) plus the beat-machine state word. The 2026-12-15
-- DuckStation input-death hypothesis: the cave bit-banged SIO0 on every
-- dispatcher tick while the gate came after the pad read, racing the game's
-- own per-frame pad read. Gate-first should leave cave writes at zero
-- whenever the state word is zero. Also, at each frame in SAMPLES: a full
-- RAM dump, so the cave's code region can be compared against
-- assemble_cave() offline (qa_nav1 precedent: EXE zero padding is live
-- string data at runtime - the counter died that way).
local CAVE_LO, CAVE_HI = 0x8004B97C, 0x8004BB7C
local bucket = BUCKET or 64
local samples = {}
for s in string.gmatch(SAMPLES or "1000,100000,300000", "[^,]+") do samples[tonumber(s)] = true end
local cave_w, game_w, bucket_no = 0, 0, 0
local function state_word()
  -- live pointer, not a load-time copy: the word changes every episode
  local p = require("ffi").cast("const uint8_t*", PCSX.getMemPtr() + 0x95DD4)
  return string.format("%08X", p[0] * 0x1000000 + p[1] * 0x10000 + p[2] * 0x100 + p[3])
end
L.on_write(0x1F801040, 0x1F80104F, function()
  local pc = L.pc()
  if pc >= CAVE_LO and pc < CAVE_HI then cave_w = cave_w + 1 else game_w = game_w + 1 end
end)
L.on_frame(function()
  local n = L.frame
  if n % bucket == 0 then
    L.log(string.format("f%-7d cave_sio_writes=%-5d game_sio_writes=%-5d state=%s",
      n, cave_w, game_w, state_word()))
    cave_w, game_w = 0, 0
    bucket_no = bucket_no + 1
  end
  if samples[n] then
    L.dump_ram(string.format("ram_f%d.bin", n))
    L.log(string.format("f%d ram dumped", n))
  end
end)