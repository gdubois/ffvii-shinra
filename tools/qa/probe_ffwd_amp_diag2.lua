-- probe_ffwd_amp_diag2.lua: hook-injected diagnostic over the d3_junon battle scene.
-- qa_ffwd_amp run 2 injected the hook (ent=1) and the route's pad input stopped
-- registering after ~f2724 - this isolates three questions:
--   1. WHEN does the dispatcher entry (0x8003D828) fire? (D_ENT transition logged per n)
--   2. Are the cached pad words (0x8009AC5C/C60/6C/70) live in this scene? The route
--      holds l1+r1 over f1800-2400; if the words move, pad sampling is alive here.
--   3. Does input survive the hook? A circle press at f2700 must move the MENU word.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local mem32 = ffi.cast("uint32_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function idx(a) return math.floor((a - 0x80000000) / 4) end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a) return mem32[idx(a)] end

local HOOK, DELAY, CAVE_ADDR = 0x8003D828, 0x8003D82C, 0x8004B97C
local HOOK_WORD = 0x08012E5F
local HOOK_RETAIL, DELAY_RETAIL = 0x3C028005, 0x8C421568
local CAVE_HEX = "d8ffbd270000a8af0400a9af0800a2af0c00a3af1000b8af1400b9af1800aaaf2000bfaf801f0a3c4a10588d1c00b8af030019344a1059ad0580013c78bb288c0100082578bb28ac01001934401059a100080334441048910200083108000015ffff6324fbff60140000000080bb288c0100082580bb28accc2e0108000000004010489142001934401059a100080334441048910200083108000015ffff6324fbff60140000000080bb288c0100082580bb28accc2e0108000000004010489100001934401059a100080334441048910200083108000015ffff6324fbff60140000000080bb288c0100082580bb28accc2e010800000000401048912148080000001934401059a100080334441048910200083108000015ffff6324fbff60140000000080bb288c0100082580bb28accc2e010800000000401048910042080025482801000c29311a002015000000007cbb288c010008257cbb28ac040018340580023c6815428c0cf6000c00000000ffff1827faff0017000000001c00b98f801f0a3c4a1059ad0000a88f0400a98f0800a28f0c00a38f1000b88f1400b98f1800aa8f2000bf8f2800bd270800e003000000001c00b98f801f0a3c4a1059ad0000a88f0400a98f0800a28f0c00a38f1000b88f1400b98f1800aa8f2000bf8f2800bd270580023c6815428c0cf6000800000000"

local PADW = {0x8009AC5C, 0x8009AC60, 0x8009AC6C, 0x8009AC70}
local MENU, D_ENT = 0x800F3896, 0x8004BB80
local END_AT = tonumber(END_AT or 2900)

local injected = false
local lastent, lastmenu = nil, nil

L.on_frame(L.safe(function(n)
  if not injected and n <= 300 then
    local w, d = r32(HOOK), r32(DELAY)
    if w == HOOK_WORD then
      injected = true
      L.log(string.format("HOOK present at n=%d", n))
    elseif w == HOOK_RETAIL and d == DELAY_RETAIL then
      for i = 1, #CAVE_HEX, 2 do
        mem[off(CAVE_ADDR) + math.floor((i - 1) / 2)] = tonumber(CAVE_HEX:sub(i, i + 1), 16)
      end
      mem32[idx(HOOK)] = HOOK_WORD
      injected = true
      L.log(string.format("HOOK injected at n=%d", n))
    end
  end

  local e = r32(D_ENT)
  if lastent ~= nil and e ~= lastent then
    L.log(string.format("ENT %d -> %d at n=%d", lastent, e, n))
  end
  lastent = e

  local m = r16(MENU)
  if lastmenu ~= nil and m ~= lastmenu then
    L.log(string.format("MENU %d %04x -> %04x (ent=%d)", n, lastmenu, m, e))
  end
  lastmenu = m

  if n % 60 == 0 then
    L.log(string.format("P %d %08x %08x %08x %08x ent=%d", n,
      r32(PADW[1]), r32(PADW[2]), r32(PADW[3]), r32(PADW[4]), e))
  end

  if n == END_AT then
    L.finish(0)
  end
end))