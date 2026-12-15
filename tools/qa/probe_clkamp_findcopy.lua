-- probe_clkamp_findcopy.lua: the hooked dispatcher store (exe 0x8003D854) never
-- executes, so the running cutscene engine may be a RAM copy of exe code that is
-- never executed at its file address (self-decompressing section). Scan main RAM
-- for the dispatcher's distinctive byte pairs and log hit addresses outside the
-- exe's own load range.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())

-- distinctive pairs (little-endian bytes in RAM order):
--   lui $s0,0x8005 ; addiu $s0,$s0,0x1548   (dispatcher base setup)
--   sw $v0,0x1568($at)                      (the retail clock store)
local PATS = {
  { "\x05\x80\x10\x3c\x48\x15\x10\x26", "base" },
  { "\x68\x15\x22\xac", "store" },
}
local LO, HI = 0x80010000, 0x80072000  -- exe load range, excluded

local function match_at(o, pat)
  for k = 1, #pat do
    if mem[o + k - 1] ~= pat:byte(k) then return false end
  end
  return true
end

L.on_frame(L.safe(function(n)
  if n ~= 3600 then return end
  local words = 0x80000
  for _, p in ipairs(PATS) do
    local pat = p[1]
    local hits = 0
    for w = 0, words - 1 do
      local o = w * 4
      local a = 0x80000000 + o
      if a < LO or a >= HI then
        local ok = true
        for k = 1, #pat do
          local b = mem[o + k - 1]
          local want = pat:byte(k)
          if b ~= want then ok = false break end
        end
        if ok then
          hits = hits + 1
          L.log(string.format("COPY %s %08x", p[2], a))
        end
      end
    end
    L.log(string.format("COPYDONE %s hits=%d", p[2], hits))
  end
end))