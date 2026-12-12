-- probe_ffwd_trace0.lua: zero-watchpoint control for the cutscene-writer trace (per-frame variant).
-- Restores d3_cap3600 (cutscene active, ~32 frames in) under emu.py --debugger with ZERO
-- watchpoints. The 3-watchpoint trace reached frame 1 then went silent inside its timeout; the
-- first zero-watchpoint run also reached only frame 1 (heartbeat every 20) in ~150s of emulator
-- time. This variant logs EVERY frame -- plus the PC and three RAM words -- to discriminate the
-- two explanations for "frame 1 and nothing after":
--   frames 1,2,3,... crawl   -> the cutscene is interpreter-clean but pathologically slow under
--                               -interpreter; dynamic tracing is budget-prohibitive, not broken.
--   only frame 1, ever       -> the cutscene code chokes (hangs) under the interpreter; the
--                               harness wall is real even past the f2200 Junon battle freeze.
-- Reads: D18 global counter (0x80062D18), episode ramp (0x800F7F50), and the display word
-- (0x800782F4 -- written every cutscene frame by the traced writers, so a non-zero value also
-- proves the ffi read path works; D18 reading 0 in the first run was suspicious).
-- Frame numbers are restore-relative (0 = the captured frame). Vars: STOP (end frame).
local STOP = tonumber(STOP or 40)
local ffi = require("ffi")
-- Read path matches pcsx_record.lua's proven form: PCSX.getMemPtr() used DIRECTLY as a cdata
-- pointer with `m + (addr - 0x80000000)` arithmetic. The first trace0 run converted the base via
-- tonumber(ffi.cast("uintptr_t", ...)) and read D18/ramp50 as 00000000 - suspicious, because the
-- full-RAM dump (L.dump_ram, same getMemPtr) put D18 at ~0x4086 mid-cutscene. If that conversion
-- yielded a wrong base, every zero was an artifact; this form removes that variable. disp2F4 is
-- written every cutscene frame, so a non-zero there proves the read path works.
local function rd32(addr)
  local ok2, v = pcall(function()
    local m = PCSX.getMemPtr()
    return ffi.cast("uint32_t*", m + (addr - 0x80000000))[0]
  end)
  return ok2 and v or nil
end
local W = { { name = "D18", addr = 0x80062D18 }, { name = "ramp50", addr = 0x800F7F50 },
            { name = "disp2F4", addr = 0x800782F4 } }
L.on_frame(L.safe(function(n)
  if n <= 120 or n % 10 == 0 then
    local parts = {}
    for _, w in ipairs(W) do
      local v = rd32(w.addr)
      parts[#parts + 1] = string.format("%s=%s", w.name, v and string.format("%08X", v) or "?")
    end
    local pc = "?"
    pcall(function() pc = string.format("%08X", L.pc()) end)
    L.log(string.format("F %d pc=%s %s", n, pc, table.concat(parts, " ")))
  end
  if n == STOP then
    L.log(string.format("DONE frame=%d", n))
    L.finish(0)
  end
end))
