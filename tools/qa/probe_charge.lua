-- probe_charge.lua: watch the limit gauges charge through a battle and snapshot the
-- moment one hits 0xFF (limit-break ready), so a legitimate limit can be triggered.
-- Runtime-state verdicts come from these RAM words, not screenshots (gotchas 2026-12-10).
-- Words: menu 0x800F3896, pause 0x800F7DE8 (bit0 clock frozen), ATB mode 0x800F7DAA
-- (2=Wait), actor 0x800F39E0, battle-speed modifier 0x800F7DA6.
-- Party structs: base 0x8009C738 stride 0x84 (disc-1 derived; the frame-200 dump here
-- re-verifies on disc 3: +0x0E level, +0x0F bar, +0x10 name, +0x22 skills).
-- Entity gauge bytes: 0x800F5E6A/9E/D2 (stride 0x34, party order).
-- Vars: CHARGE_OUT (state path on first full bar), ARM, GIVEUP.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function off(a) return a - 0x80000000 end
local function r8(a) return mem[off(a)] end
local function r16(a) local o = off(a) return mem[o] + mem[o + 1] * 256 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local PARTY, STRIDE = 0x8009C738, 0x84
local GAUGE = {0x800F5E6A, 0x800F5E9E, 0x800F5ED2}
local MENU, PAUSE, MODE, ACTOR = 0x800F3896, 0x800F7DE8, 0x800F7DAA, 0x800F39E0
local ARM = tonumber(ARM or 4200)
local GIVEUP = tonumber(GIVEUP or 30000)

local dumped, flipped, saved, gaveup = false, false, false, false
local function bars()
  local t = {}
  for i = 0, 2 do
    t[#t + 1] = string.format("%d:%02x/%02x/%02x", i,
      r8(PARTY + i * STRIDE + 0x0E), r8(PARTY + i * STRIDE + 0x0F), r8(GAUGE[i + 1]))
  end
  return table.concat(t, " ")
end

L.on_frame(L.safe(function(n)
  if not dumped and n >= 200 then
    dumped = true
    for i = 0, 2 do
      local t = {}
      for a = PARTY + i * STRIDE, PARTY + i * STRIDE + 0x3F, 2 do
        t[#t + 1] = string.format("%04x", r16(a))
      end
      L.log(string.format("STRUCT%d %s", i, table.concat(t, " ")))
    end
  end
  if n < ARM then return end
  -- Wait mode freezes the clock while the command menu is open, so enemies would never
  -- attack and the bars would never charge: hold the mode word at Active while armed.
  if not flipped or n % 300 == 0 then
    mem[off(MODE)] = 1
    mem[off(MODE) + 1] = 0
    flipped = true
  end
  if n % 30 == 0 then
    L.log(string.format("F %d menu=%04x pause=%04x mode=%04x actor=%08x %s",
      n, r16(MENU), r16(PAUSE), r16(MODE), r32(ACTOR), bars()))
  end
  for i = 0, 2 do
    if r8(PARTY + i * STRIDE + 0x0F) == 0xFF and not saved then
      saved = true
      L.log(string.format("FULL slot %d frame %d %s", i, n, bars()))
      L.shot(string.format("full%d_f%d", i, n))
      if CHARGE_OUT then L.save_state(CHARGE_OUT) end
    end
  end
  if n > GIVEUP and not gaveup and not saved then
    gaveup = true
    L.log(string.format("GIVEUP frame %d %s", n, bars()))
  end
end))