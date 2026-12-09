-- hunk_exec.lua v2 -- execution proof for the timer/Haste hunk (BATTLE.X file 0xEA04).
--
-- v1 result: hunk LOADED at RAM 0x800AEA04, opening battle fought and won, but a 1-byte read bp
-- on the speed modifier never fired (readHits=0) -- a false negative: PCSX-Redux read bps fire on
-- access-width match, and the hunk's `lhu` at 0xE9F8 is a 2-byte access.
-- v2 (this file) fixed the width (2-byte read bp) and added an exec bp on the block entry.
-- Outcome: the hunk IS executing - the block at 0xEA04 ran 232,960x and the hunk's own lhu at
-- 0x800AE9F8 read the speed modifier (0x800F7DA6). See docs/history.md (2026-12-09) + gotchas.
local ffi = require("ffi")

-- TIMER_CT: the 28 bytes atb_port.py writes at file offset 0xEA04 (little-endian in
-- file AND RAM -- docs/skill-gotchas.md).
local CT = string.char(
  0x43,0x98,0x12,0x00,  -- 0xEA04 sra r19,r18,0x01   (retail: ori r19,r0,0x22)
  0x40,0x90,0x12,0x00,  -- 0xEA08 sll r18,r18,0x01
  0x00,0x01,0x22,0x32,  -- 0xEA0C andi r2,r17,0x0100
  0x03,0x00,0x40,0x10,  -- 0xEA10 beq r2,r0,+0xC (-> 0xEA20)
  0x43,0x98,0x12,0x00,  -- 0xEA14 sra r19,r18,0x01   (retail: ori r19,r0,0x44)
  0x21,0x90,0x53,0x02,  -- 0xEA18 addu r18,r18,r19   (retail: sll r18,r18,0x01)
  0x43,0x98,0x12,0x00)  -- 0xEA1C sra r19,r18,0x01   (retail: ori r19,r0,0x88)

local SPEED = 0x800F7DA6   -- global Battle Speed modifier (documented: atb_port.py:15)
local BLOCK = 0x800AEA04   -- hunk entry = guest 0x800A0000 + 0xEA04 (v1 RAM scan confirmed)
local LHU   = 0x800AE9F8   -- the unchanged lhu immediately before the block that reads SPEED

local execHits, readTotal, found = 0, 0, false
local seenPC = {}

-- exec bp on the block entry (registered at load; deterministic address, dormant until
-- BATTLE.X is loaded and the routine is reached)
L.on_exec(BLOCK, function()
  execHits = execHits + 1
  if execHits <= 3 then
    L.log(string.format("BLOCK EXEC #%d frame=%d pc=%08X", execHits, L.frame, L.pc()))
  end
end)

-- 2-byte read bp on SPEED; log the first hit per distinct reader PC so we can see whether
-- the hunk's lhu (0x800AE9F8) is among them, plus a running total
L.on_read(SPEED, SPEED + 1, function(addr, width)
  readTotal = readTotal + 1
  local pc = L.pc()
  if not seenPC[pc] then
    seenPC[pc] = true
    local tag = (pc >= LHU - 8 and pc <= LHU + 8) and "   <== HUNK LHU" or ""
    L.log(string.format("SPEED READ pc=%08X width=%d frame=%d%s", pc, width, L.frame, tag))
  end
end)

L.on_frame(function(n)
  if n > 0 and n % 1200 == 0 then
    L.log(string.format("f%d: blockExec=%d speedReads=%d found=%s", n, execHits, readTotal, tostring(found)))
  end
  if found then return end
  if n < 5000 or n % 400 ~= 0 then return end
  local ok, pos = pcall(function()
    return ffi.string(PCSX.getMemPtr(), 0x200000):find(CT, 1, true)
  end)
  if ok and pos then
    found = true
    L.log(string.format("LOADED: hunk 28B at RAM %08X (frame %d)", 0x80000000 + (pos - 1), n))
  elseif not ok then
    L.log(string.format("f%d: RAM scan error: %s", n, tostring(pos)))
  end
end)
