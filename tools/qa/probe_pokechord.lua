-- probe_pokechord.lua: chord-gate amplification test on a mid-episode restore.
-- The state-in resume context never delivers pad input to the decoded word
-- 0x80062D78 (qa_padiso, 2026-12-17), so the route's chord hold is inert there.
-- This probe pokes the decoded word directly each frame (FFWD_POKE=1) and logs
-- the clk word every frame, so the dispatcher's per-frame rate is readable with
-- and without the chord seen by the injected cave.
local STATE, CLK, PAD = 0x80095DD4, 0x80051568, 0x80062D78
local POKE = tonumber(os.getenv("FFWD_POKE") or "") or 0
-- POKEVAL: the poked word; 0x0303 (771) sets L2+R2 in both halfword byte
-- positions so the cave gate fires under either halfword read convention.
local POKEVAL = tonumber(POKEVAL or os.getenv("FFWD_POKEVAL") or "3")
local mem = PCSX.getMemPtr()
local function rd(a) return ffi.cast("uint32_t*", mem + (a - 0x80000000))[0] end
local function wr32(a, v) ffi.cast("uint32_t*", mem + (a - 0x80000000))[0] = v end
L.on_frame(function(f)
  if POKE ~= 0 then wr32(PAD, POKEVAL) end
  L.log(string.format("f%d state=%04x clk=%08x pad=%04x",
    f, rd(STATE) & 0xFFFF, rd(CLK), rd(PAD) & 0xFFFF))
end)
