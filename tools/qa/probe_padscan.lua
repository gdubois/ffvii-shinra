-- probe_padscan.lua: find the guest-side HELD pad word by RAM diffing.
-- The per-entity words at 0x800F83E0/E4 are event masks, not held state (qa_ffwd23/24:
-- frozen through a 4000-frame up-hold), so the hook's chord gate has no source yet.
-- Method: snapshot two idle frames (800, 860); at each held window (up/r1/l1/chord)
-- log every word that was idle-stable (snapA==snapB) but changed since - those are
-- input-driven. The held word shows up in all four scans with disjoint button bits.
local ffi = require("ffi")
local hw32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function rd(a) return hw32[math.floor((a - 0x80000000) / 4)] end
local LO, HI = 0x80080000, 0x80100000  -- exe data + module data/bss
local snapA, snapB = {}, {}
local function scan(f, tag)
  local n = 0
  for a = LO, HI - 4, 4 do
    local i = math.floor((a - LO) / 4)
    if snapA[i] == snapB[i] then
      local cur = rd(a)
      if cur ~= snapB[i] then
        L.log(string.format("CAND %s %08X old=%08X new=%08X", tag, a, snapB[i], cur))
        n = n + 1
      end
    end
  end
  L.log(string.format("SCAN %s %d candidates", tag, n))
end
L.on_frame(L.safe(function(n)
  if n == 9960 then
    for a = LO, HI - 4, 4 do snapA[math.floor((a - LO) / 4)] = rd(a) end
  elseif n == 10020 then
    for a = LO, HI - 4, 4 do snapB[math.floor((a - LO) / 4)] = rd(a) end
  elseif n == 10500 then
    scan(10500, "up")
  elseif n == 11500 then
    scan(11500, "r1")
  elseif n == 12500 then
    scan(12500, "l1")
  elseif n == 13500 then
    scan(13500, "chord")
  elseif n == 14200 then
    scan(14200, "idle2")
  elseif n == 14500 then
    L.finish(0)
  end
end))