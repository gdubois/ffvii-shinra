-- probe_clkwrite.lua: execution census of the cutscene clock 0x80051568.
-- A write breakpoint on the clock word logs every writer PC (first 60 in the
-- episode window, plus a per-PC histogram at flush); an exec breakpoint at the
-- hook cave head (0x8004B97C) counts cave entries, gate-pass included.
-- CHORD=1 holds L2+R2 across the episode window (the hook's amplify path);
-- CHORD=0 is the control arm. Needs emu.py --debugger (interpreter).
local STATE, CLK, CAVE = 0x80095DD4, 0x80051568, 0x8004B97C
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local function rd(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + (a - 0x80000000))[0] end

local hist, nwrite, cavehits = {}, 0, 0
local window, chord, t0, held, flushed = false, false, 0, false, false

-- both breakpoints at load: an exec hook must be registered before L.on_frame runs
L.on_exec(CAVE, L.safe(function() cavehits = cavehits + 1 end))
L.on_write(CLK, CLK + 3, L.safe(function(addr, width, cause)
  nwrite = nwrite + 1
  local pc = L.pc()
  local key = string.format("%08x", pc)
  hist[key] = (hist[key] or 0) + 1
  if window and nwrite <= 60 then
    L.log(string.format("W f%d pc=%08x clk=%08x state=%04x", L.frame, pc, rd(CLK), rd(STATE) & 0xFFFF))
  end
end))

local function flush(why)
  flushed = true
  local keys = {}
  for k in pairs(hist) do keys[#keys + 1] = k end
  table.sort(keys)
  L.log(string.format("FLUSH(%s) cave=%d wr=%d", why, cavehits, nwrite))
  for _, k in ipairs(keys) do L.log(string.format("H %s %d", k, hist[k])) end
  -- second copy: the log line above is the one that can truncate under load
  L.log(string.format("FLUSH2(%s) cave=%d wr=%d keys=%d", why, cavehits, nwrite, #keys))
end

L.on_frame(function(f)
  local st = rd(STATE) & 0xFFFF
  if f % 10 == 0 then
    L.log(string.format("f%d state=%04x clk=%08x cave=%d wr=%d", f, st, rd(CLK), cavehits, nwrite))
  end
  if st == 2 and not chord then
    chord, t0 = true, f
    window = true
    L.log(string.format("EP_START f%d", f))
  elseif chord and st ~= 2 then
    L.log(string.format("EP_END f%d (state=%04x)", f, st))
    window = false
    if held then pad.clearOverride(B.L2); pad.clearOverride(B.R2); held = false end
  end
  if chord and CHORD ~= 0 and st == 2 and f - t0 <= 900 then
    if not held then pad.setOverride(B.L2); pad.setOverride(B.R2); held = true end
  end
  if not flushed and (chord and f - t0 > 1200 or f > 7000) then flush(chord and "ep" or "timeout") end
end)