-- probe_traceclk.lua: writer census for the cutscene clock word during a live episode.
-- Counts every writer PC (L.on_write on 0x80051568) and every execution of the hook
-- site 0x8003D854 (L.on_exec), logging the running table every 300 frames. Needs
-- emu.py --debugger. CHORD=1 arms L2+R2 from the first state==2 frame.
local STATE, CLK = 0x80095DD4, 0x80051568
local HOOK = 0x8003D854
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local mem = PCSX.getMemPtr()
local function rd(a) return ffi.cast("uint32_t*", mem + (a - 0x80000000))[0] end

local writers, hookhits = {}, 0
L.on_write(CLK, CLK, function()
  local pc = L.pc()
  writers[pc] = (writers[pc] or 0) + 1
end)
L.on_exec(HOOK, function()
  hookhits = hookhits + 1
end)

local chord, t0, held = false, 0, false
L.on_frame(function(f)
  if f % 100 == 0 then
    local parts = {}
    for pc, n in pairs(writers) do parts[#parts + 1] = string.format("%08x:%d", pc, n) end
    table.sort(parts)
    L.log(string.format("f%d state=%04x hookexec=%d writers=%s",
      f, rd(STATE) & 0xFFFF, hookhits, table.concat(parts, " ")))
  end
  local st = rd(STATE) & 0xFFFF
  if st == 2 and not chord then
    chord, t0 = true, f
    L.log(string.format("EP_START f%d", f))
  elseif chord and st ~= 2 then
    L.log(string.format("EP_END f%d (state=%04x)", f, st))
    chord = false
  end
  if chord and CHORD ~= 0 and f - t0 <= 900 then
    if not held then pad.setOverride(B.L2); pad.setOverride(B.R2); held = true end
    if f - t0 == 900 then
      pad.clearOverride(B.L2); pad.clearOverride(B.R2); held = false
    end
  end
end)