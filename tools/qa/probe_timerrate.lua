-- probe_timerrate.lua -- runtime measurement of the timer/Haste hunk tick rates.
-- PHASE=A (discovery): watchpoint writers of speed(0x800F7DA6)/mode(0x800F7DAA)/
--   config(0x8009D7BE); periodic state dumps; per-frame battle-window dumps.
-- PHASE=B (measurement): per-setting, per-status gauge/triple sampling (filled in
--   after Phase A reveals the config->speed-modifier mapping).
-- PHASE=C (input-byte sweep): pokes the SPD input byte 0x8009D7BC every frame
--   (--var SPD_X=0|128|254) and samples the consumption chain per battle frame.
-- PHASE=E (bit-9 landing): PHASE-C's SPD control + forcing status-word bit 9
--   (0x200, the hunk's DS/Slow-numb branch) on e0; waits for the SIDE-flip
--   recompute event and samples the landing. One run per setting (SPD is
--   computed from x only at battle init): --var SPD_X=<0|128|254>.
--
-- Anchors (from static analysis of BATTLE.X @ 0x800A0000, work/qa_timerrate/engine_disasm.txt):
--   status word SW[e]   = word  @ 0x800F83E0 + 104*e   (hunk fn 0x800AE954 reads it)
--   timer triple T[e]   = hw    @ 0x800F5BB8 + 68*e  (+0 $s2 scaled speed, +2 delta, +0xA $s3)
--   master clock CLK    = hw    @ 0x800F7DB4  (+= [0x800F7DA6] per frame, carry @ 0x2000)
--   speed modifier SPD  = hw    @ 0x800F7DA6 ; divisor DIV = hw @ 0x800F7DA8
--   ATB mode MODE       = hw    @ 0x800F7DAA ; turn-side SIDE = hw @ 0x800F499C
--   turn clock TC       = word  @ 0x800F49A0 + 40*SIDE
--   gauge A GA[e]       = word  @ 0x800F49A8 + 40*SIDE + 4*e  (+= T0[e] per frame)
--   gauge B GB[e]       = word  @ 0x800F49F8 + 40*SIDE + 4*e  (+= TA[e] per frame)
--   config word CFG     = hw    @ 0x8009D7BE  (bits 6-7 ATB mode; bits 2-3 candidate Battle Speed)

local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local hw = ffi.cast("uint16_t*", mem)
local w = ffi.cast("uint32_t*", mem)

local function rd16(a) return hw[math.floor((a - 0x80000000) / 2)] end
local function rd32(a) return w[math.floor((a - 0x80000000) / 4)] end
local function wr16(a, v) hw[math.floor((a - 0x80000000) / 2)] = v end

local PHASE = PHASE or "A"

if PHASE == "A" then
  local hits = { [0x800F7DA6] = 0, [0x800F7DAA] = 0, [0x8009D7BE] = 0 }
  local names = { [0x800F7DA6] = "SPD", [0x800F7DAA] = "MODE", [0x8009D7BE] = "CFG" }
  for _, a in ipairs({ 0x800F7DA6, 0x800F7DAA, 0x8009D7BE }) do
    L.on_write(a, a + 1, function(addr, width, cause)
      if hits[a] >= 300 then return end
      hits[a] = hits[a] + 1
      if hits[a] <= 40 or hits[a] % 50 == 0 then
        L.log(string.format("W %s addr=%08X val=%04X pc=%08X f=%d w=%s a=%s",
          names[a], a, rd16(a), L.pc(), L.frame, tostring(width), tostring(addr)))
      end
    end)
  end

  local battleF = nil
  local lastClk = nil
  L.on_frame(L.safe(function(n)
    -- compact global state every 120 frames
    if n % 120 == 0 then
      L.log(string.format("S f=%d SPD=%04X DIV=%04X MODE=%04X CLK=%04X TCK=%04X SIDE=%d",
        n, rd16(0x800F7DA6), rd16(0x800F7DA8), rd16(0x800F7DAA),
        rd16(0x800F7DB4), rd16(0x800F7DB0), rd16(0x800F499C)))
    end
    -- battle-start marker: triple/status word activity or clock movement
    if not battleF then
      local t = rd32(0x800F5BB8 + 68 * 3)
      local c = rd16(0x800F7DB4)
      local moved = lastClk and c ~= lastClk
      lastClk = c
      if t ~= 0 or (c ~= 0 and moved) then
        battleF = n
        L.log(string.format("BATTLE? f=%d T0[3]=%08X CLK=%04X", n, t, c))
      end
    end
    -- per-frame dumps in the battle window (once detected, 300 frames)
    if battleF and n >= battleF and n < battleF + 300 and n % 10 == 0 then
      local parts = {}
      for e = 0, 9 do
        parts[#parts + 1] = string.format("e%d:SW=%08X,MB=%02X,T=%04X/%04X/%04X,GA=%X,GB=%X",
          e, rd32(0x800F83E0 + 104 * e), mem[0x800F83F4 + 104 * e - 0x80000000],
          rd16(0x800F5BB8 + 68 * e), rd16(0x800F5BBA + 68 * e), rd16(0x800F5BC2 + 68 * e),
          rd32(0x800F49A8 + 40 * rd16(0x800F499C) + 4 * e),
          rd32(0x800F49F8 + 40 * rd16(0x800F499C) + 4 * e))
      end
      L.log(string.format("B f=%d CLK=%04X TC=%08X %s", n, rd16(0x800F7DB4),
        rd32(0x800F49A0 + 40 * rd16(0x800F499C)), table.concat(parts, " ")))
    end
    -- full first-enemy record dump near the end (identify HP/MP fields)
    if n == 24000 then
      local parts = {}
      for i = 0, 25 do
        parts[#parts + 1] = string.format("%08X", rd32(0x800F83E0 + 104 * 3 + 4 * i))
      end
      L.log("REC3 " .. table.concat(parts, " "))
    end
  end))
end

-- ---------------------------------------------------------------------------
-- PHASE=B (measurement). Drives the opening battle's status timer and measures
-- ticks-per-frame vs the Battle Speed modifier (SPD 0x800F7DA6) and Haste.
--
-- Mechanism (static, work/qa_timerrate/engine_disasm.txt + tools/atb_port.py):
--   hunk fn 0x800AE954 (BATTLE.X 0xE954, guest 0x800AE954) runs per entity/frame:
--     $s1 = SW[e] = word @ 0x800F83E0 + 104*e        (status word)
--     $s2 = SPD  = hw   @ 0x800F7DA6                 (Battle Speed modifier)
--     patched block 0xEA04..0xEA1C (tools/atb_port.py TIMER_CT):
--       no Haste : $s3 = SPD>>1      $s2 = SPD*2
--       Haste    : $s3 = SPD*1.5     $s2 = SPD*3      (retail: $s3 const 0x22/0x88, $s2 SPD*2/SPD*4)
--     stored per entity at triple T[e] = 0x800F5BB8 + 68*e:
--       T+0x0 = $s2 (hw)   T+0x2 = $v1 (hw)   T+0xA = $s3 (hw)
--   The accumulator (0x800B01B0) adds SPD to the turn clock word @ 0x800F49A0+4*SIDE
--   and T+0 to the per-entity ATB gauge each frame.
--   Retail DS/Slow-numb timer rate = $s3 const 34; the patch makes it SPD>>1, so the
--   Battle-Speed ratios are (SPD>>1)/34 -> claim 4x/1.34x/0.79x => SPD {272,91,54}.
--
-- This phase: detect battle (MODE 2/3), dump context + entity records, then sweep SPD
-- and toggle the Haste bit (SW 0x100) on one enemy, sampling T+0/T+0xA and the records.
-- ---------------------------------------------------------------------------
if PHASE == "B" then
  local CFG, SPDB, SPD, DIV = 0x8009D7BE, 0x80062C00, 0x800F7DA6, 0x800F7DA8
  local MODE, CLK, SIDE = 0x800F7DAA, 0x800F7DB4, 0x800F499C
  local TRI, SWB = 0x800F5BB8, 0x800F83E0
  local function wr32(a, v) w[math.floor((a - 0x80000000) / 4)] = v end

  -- catch the battle-init writer of the Battle Speed modifier (pre-measurement only,
  -- so the per-frame SPD re-asserts below do not flood the log)
  local measStart = 1 << 30
  local spdHits = 0
  L.on_write(SPD, SPD + 1, function()
    if L.frame < measStart and spdHits < 80 then
      spdHits = spdHits + 1
      L.log(string.format("SPDW val=%04X pc=%08X f=%d", rd16(SPD), L.pc(), L.frame))
    end
  end)

  local phase, mcount, discN = "wait", 0, 0
  local enemy, origSPD = 0, 0
  local seqStep, seqEnd, endRun, curSPD = 0, 0, 0, 0
  -- measurement steps: {label, frames, spdTarget}. SPD is re-asserted every frame;
  -- the Haste bit is forced/cleared by label in the sample loop.
  local steps
  local function buildSteps()
    local o = origSPD
    steps = {
      { "base",      150, o },
      { "spd_2x",    130, o * 2 },
      { "spd_4x",    130, o * 4 },
      { "spd_rest",   60, o },
      { "haste",     150, o },
      { "haste_off",  80, o },
      { "spd_half",  120, math.floor(o / 2) },
      { "spd_3x",    120, o * 3 },
      { "spd_s54",   120, 54 },
      { "spd_s272",  120, 272 },
    }
  end

  L.on_frame(L.safe(function(n)
    local m = rd16(MODE)
    if phase == "wait" then
      if m == 2 or m == 3 then mcount = mcount + 1 else mcount = 0 end
      if mcount >= 5 then
        phase = "discover"; discN = n; origSPD = rd16(SPD)
        L.log(string.format("BATTLE f=%d MODE=%d SPD=%04X DIV=%04X CFG=%04X SPDB=%02X/%04X/%04X CLK=%04X SIDE=%d origSPD=%04X",
          n, m, rd16(SPD), rd16(DIV), rd16(CFG), mem[SPDB - 0x80000000],
          rd16(SPDB + 4), rd16(SPDB + 6), rd16(CLK), rd16(SIDE), origSPD))
        for e = 0, 9 do
          local parts = {}
          for i = 0, 25 do parts[#parts + 1] = string.format("%08X", rd32(SWB + 104 * e + 4 * i)) end
          L.log(string.format("REC e%d %s", e, table.concat(parts, " ")))
        end
      end
      return
    end
    if phase == "discover" then
      if n - discN <= 130 then
        local parts = {}
        for e = 0, 9 do
          parts[#parts + 1] = string.format("e%d:SW=%08X,T0=%04X,T2=%04X,TA=%04X",
            e, rd32(SWB + 104 * e), rd16(TRI + 68 * e), rd16(TRI + 68 * e + 2), rd16(TRI + 68 * e + 0xA))
        end
        L.log(string.format("D f=%d SPD=%04X DIV=%04X CLK=%04X SIDE=%d TC=%08X %s",
          n, rd16(SPD), rd16(DIV), rd16(CLK), rd16(SIDE),
          rd32(0x800F49A0 + 4 * rd16(SIDE)), table.concat(parts, " ")))
        if n - discN == 130 then
          local best, bi = -1, 0
          for e = 0, 9 do local t = rd16(TRI + 68 * e); if t > best then best, bi = t, e end end
          enemy = bi; phase = "measure"; seqStep = 1; buildSteps(); seqEnd = n + steps[1][2]
          measStart = n; curSPD = steps[1][3]; wr16(SPD, curSPD)
          L.log(string.format("MEASURE start f=%d enemy=e%d origSPD=%04X steps=%d", n, enemy, origSPD, #steps))
        end
        return
      end
    end
    if phase == "measure" then
      -- battle-ended guard: if MODE leaves {2,3} for 60 frames, stop (data stale)
      if m == 2 or m == 3 then endRun = 0 else endRun = endRun + 1 end
      if endRun > 60 then
        L.log(string.format("ENDED f=%d MODE=%d (battle over mid-sequence at step %d)", n, m, seqStep))
        phase = "done"; return
      end
      if n >= seqEnd then
        seqStep = seqStep + 1
        if seqStep > #steps then
          L.log(string.format("DONE f=%d", n)); phase = "done"; return
        end
        local st = steps[seqStep]
        curSPD = st[3]; wr16(SPD, curSPD)
        seqEnd = n + st[2]
        L.log(string.format("STEP %s f=%d SPD=%04X SW[e%d]=%08X", st[1], n, rd16(SPD), enemy, rd32(SWB + 104 * enemy)))
      end
      -- per-frame sample: enemy triple + GA/GB gauges + master clock + record words 0..15
      local lbl = steps[seqStep][1]
      local eb = SWB + 104 * enemy
      -- force the target SPD every frame (game may rewrite it); keep the Haste bit
      -- forced/cleared for the whole haste window (game may rewrite SW)
      wr16(SPD, curSPD)
      if lbl == "haste" then wr32(eb, rd32(eb) | 0x100)
      elseif lbl == "haste_off" then wr32(eb, rd32(eb) & ~0x100) end
      local parts = {}
      for i = 0, 15 do parts[#parts + 1] = string.format("%08X", rd32(eb + 4 * i)) end
      L.log(string.format(("M %s f=%d SPD=%04X DIV=%04X SIDE=%d CLK=%04X TCK=%04X TC=%08X " ..
        "T0=%04X T2=%04X TA=%04X GA0=%08X GA1=%08X GB0=%08X GB1=%08X SW=%08X REC %s"),
        steps[seqStep][1], n, rd16(SPD), rd16(DIV), rd16(SIDE),
        rd16(0x800F7DB4), rd16(0x800F7DB0), rd32(0x800F49A0 + 4 * rd16(SIDE)),
        rd16(TRI + 68 * enemy), rd16(TRI + 68 * enemy + 2), rd16(TRI + 68 * enemy + 0xA),
        rd32(0x800F49A8 + 4 * enemy), rd32(0x800F49A8 + 40 + 4 * enemy),
        rd32(0x800F49F8 + 4 * enemy), rd32(0x800F49F8 + 40 + 4 * enemy),
        rd32(eb), table.concat(parts, " ")))
      return
    end
  end))
end

-- PHASE=C (input-byte sweep). The SPD function (BATINI module offset 0x85C, VA
-- 0x801B085C) computes SPD = floor(65536 / (2*(floor(x*480/256)+120))) from the
-- input byte x = lbu[0x8009D7BC], read once at battle init; the exe config
-- initializer hardcodes x=128 there at boot and no other writer exists in the
-- tree (static scan of the boot exe + every .X module, 2026-12-13). So the
-- sweep pokes x every frame from load (the initializer runs once at boot; the
-- re-assert wins), lets battle init compute SPD = f(x), and samples the
-- consumption chain per battle frame: SPD, master clock, triple T0/T2/TA,
-- ATB gauges, status word. --var SPD_X=<0|128|254> picks the setting.
-- Expected: x=0 -> SPD=273, T0=546; x=128 -> SPD=91, T0=182 (control, = runB);
-- x=254 -> SPD=54, T0=108.
if PHASE == "C" then
  local BC, SPD, DIV, CLK, MODE, SIDE = 0x8009D7BC, 0x800F7DA6, 0x800F7DA8,
    0x800F7DB4, 0x800F7DAA, 0x800F499C
  local TRI, SWB, GA = 0x800F5BB8, 0x800F83E0, 0x800F49A8
  local X = SPD_X or 128
  local function wr8(a, v) mem[a - 0x80000000] = v end
  wr8(BC, X)
  local mcount, phase, battleF, gone = 0, "wait", 0, 0
  L.on_frame(L.safe(function(n)
    wr8(BC, X)
    local m = rd16(MODE)
    if phase == "wait" then
      if m == 2 or m == 3 then mcount = mcount + 1 else mcount = 0 end
      if mcount >= 5 then
        phase = "sample"
        battleF = n
        L.log(string.format("C BATTLE f=%d X=%d BC=%02X SPD=%04X DIV=%04X CLK=%04X MODE=%d",
          n, X, mem[BC - 0x80000000], rd16(SPD), rd16(DIV), rd16(CLK), m))
      end
      return
    end
    if phase == "done" then return end
    if m ~= 2 and m ~= 3 then gone = gone + 1 else gone = 0 end
    if n - battleF > 900 or gone > 60 then
      L.log(string.format("C END f=%d X=%d", n, X))
      phase = "done"
      return
    end
    L.log(string.format(
      ("C f=%d X=%d BC=%02X SPD=%04X DIV=%04X CLK=%04X MODE=%d SIDE=%d " ..
       "e0:T0=%04X T2=%04X TA=%04X SW=%08X e4:T0=%04X T2=%04X TA=%04X " ..
       "GAP=%08X GAE=%08X"),
      n, X, mem[BC - 0x80000000], rd16(SPD), rd16(DIV), rd16(CLK), m, rd16(SIDE),
      rd16(TRI), rd16(TRI + 2), rd16(TRI + 0xA), rd32(SWB),
      rd16(TRI + 68 * 4), rd16(TRI + 68 * 4 + 2), rd16(TRI + 68 * 4 + 0xA),
      rd32(GA), rd32(GA + 40)))
  end))
end
-- PHASE=D (writer identification): watchpoint over e0's triple head T0/TA
--   (0x800F5BB8, 0x800F5BC2). Names every CPU writer by PC.
--   Run 1 (false battle detect at f=1205 on boot garbage) showed: hunk writes
--   T0=0/TA=0 at battle init (f=17891, dead path), then NO further CPU writes
--   - yet PHASE-C saw T0=182/TA=91 persisting. Run 2 arms at a fixed frame
--   (battle is f~17891 on this route in every run) and samples the triple every
--   10 frames: a value change with no hit in between proves a non-CPU writer
--   (DMA), or the hunk simply does not run per frame.
if PHASE == "D" then
  local HEAD = 0x800F5BB8
  local total = 0
  local pcCount = {}
  local function onHit(addr, width, cause)
    total = total + 1
    local pc = L.pc()
    pcCount[pc] = (pcCount[pc] or 0) + 1
    if total <= 400 then
      L.log(string.format("D f=%d addr=%08X off=%d w=%s val=%04X pc=%08X n=%d",
        L.frame, addr, addr - HEAD, tostring(width), rd16(addr), pc, total))
    end
    if total % 50 == 0 then
      local parts = {}
      for p, c in pairs(pcCount) do
        parts[#parts + 1] = string.format("%08X:%d", p, c)
      end
      table.sort(parts)
      L.log(string.format("D PCS n=%d %s", total, table.concat(parts, " ")))
    end
  end
  -- canary: TC[0]/TC[1] low halfwords advance every battle frame (the
  -- accumulator writes TC += SPD per frame). If the canary fires while T0/TA
  -- stay silent and the sampled values change, the TA writer is non-CPU (DMA).
  local canary = 0
  local function onCanary(addr, width, cause)
    canary = canary + 1
    if canary % 200 == 1 then
      L.log(string.format("D CANARY f=%d addr=%08X n=%d", L.frame, addr, canary))
    end
  end
  local phase = "wait"
  L.on_frame(L.safe(function(n)
    if phase == "done" then return end
    if phase == "wait" then
      if n < 17500 then return end
      -- arm here: battle init is f~17891 on this route in every run
      L.on_write(HEAD, HEAD + 1, onHit)
      L.on_write(HEAD + 0xA, HEAD + 0xB, onHit)
      L.on_write(0x800F49A0, 0x800F49A1, onCanary)
      L.on_write(0x800F49A4, 0x800F49A5, onCanary)
      phase = "battle"
      L.log(string.format("D ARMED f=%d", n))
    end
    if n > 19800 then
      L.log(string.format("D END f=%d total=%d", n, total))
      phase = "done"
      return
    end
    if n % 10 == 0 then
      L.log(string.format(
        ("D S f=%d SPD=%04X e0:T0=%04X T2=%04X TA=%04X SW=%08X " ..
         "e1TA=%04X e4T0=%04X e4TA=%04X n=%d can=%d"),
        n, rd16(0x800F7DA6), rd16(HEAD), rd16(HEAD + 2), rd16(HEAD + 0xA),
        rd32(0x800F83E0), rd16(HEAD + 68 + 0xA),
        rd16(HEAD + 68 * 4), rd16(HEAD + 68 * 4 + 0xA), total, canary))
    end
  end))
end

-- PHASE=E (bit-9 landing test). The hunk fn 0x800AE954 recomputes a triple
--   only on battle events (SIDE flips - runB showed e0's triple recompute on
--   every side change, ~4 frames apart in the opening battle), reading SPD and
--   SW at run time. Decoded patched paths (delay slots 0xEA04/0xEA14 execute
--   on both arms): bit9 set -> (T0,T2,TA) = (SPD, delta, SPD>>1); base ->
--   (2*SPD, delta, SPD); Haste (bit 8) -> (3*SPD, delta, (3*SPD)>>1).
--   Sequence per run: base window (30 f, bit kept clear, record the base
--   triple) -> force bit9 every frame -> wait for the triple to change (LAND)
--   -> hold 60 f -> clear -> wait for the base return (RETURN). NOLAND after
--   120 f keeps poking up to 240 f (LAND-LATE) before GIVEUP.
--   Predicted landing: T0=SPD, TA=SPD>>1; TA vs retail const 34 gives the
--   module's claimed ratios SPD/68 = 4.00x/1.32x/0.79x at SPD 273/91/54.
if PHASE == "E" then
  local BC, SPD, DIV, MODE, SIDE = 0x8009D7BC, 0x800F7DA6, 0x800F7DA8,
    0x800F7DAA, 0x800F499C
  local TRI, SWB, TC = 0x800F5BB8, 0x800F83E0, 0x800F49A0
  local X = SPD_X or 128
  local ENEMY, CTRL = 0, 4
  local B9 = 0x200
  local function wr8(a, v) mem[a - 0x80000000] = v end
  local function wr32(a, v) w[math.floor((a - 0x80000000) / 4)] = v end
  wr8(BC, X)
  local mcount, phase, battleF, gone = 0, "wait", 0, 0
  local step, stepF = "base", 0
  local baseT0, baseTA, landF = 0, 0, 0
  L.on_frame(L.safe(function(n)
    wr8(BC, X)
    local m = rd16(MODE)
    if phase == "wait" then
      if m == 2 or m == 3 then mcount = mcount + 1 else mcount = 0 end
      if mcount >= 5 then
        phase = "run"; battleF = n; stepF = n
        L.log(string.format("E BATTLE f=%d X=%d BC=%02X SPD=%04X DIV=%04X MODE=%d",
          n, X, mem[BC - 0x80000000], rd16(SPD), rd16(DIV), m))
      end
      return
    end
    if phase == "done" then return end
    if m ~= 2 and m ~= 3 then gone = gone + 1 else gone = 0 end
    if n - battleF > 700 or gone > 60 then
      L.log(string.format("E END f=%d X=%d landF=%d step=%s", n, X, landF, step))
      phase = "done"; return
    end
    local eb = SWB + 104 * ENEMY
    local t0 = rd16(TRI + 68 * ENEMY)
    local t2 = rd16(TRI + 68 * ENEMY + 2)
    local ta = rd16(TRI + 68 * ENEMY + 0xA)
    local sw = rd32(eb)
    if step == "base" then
      if sw & B9 ~= 0 then wr32(eb, sw & ~B9) end
      if n - stepF >= 30 then
        baseT0, baseTA = t0, ta
        step = "on"; stepF = n
        L.log(string.format("E BASE f=%d T0=%04X T2=%04X TA=%04X SW=%08X SPD=%04X -> forcing bit9",
          n, t0, t2, ta, sw, rd16(SPD)))
      end
    elseif step == "on" then
      wr32(eb, rd32(eb) | B9)
      if t0 ~= baseT0 or ta ~= baseTA then
        landF = n; step = "landed"; stepF = n
        L.log(string.format(("E LAND f=%d T0=%04X T2=%04X TA=%04X SW=%08X SIDE=%d " ..
          "(base T0=%04X TA=%04X SPD=%04X; predict T0=%04X TA=%04X)"),
          n, t0, t2, ta, rd32(eb), rd16(SIDE), baseT0, baseTA, rd16(SPD),
          rd16(SPD), math.floor(rd16(SPD) / 2)))
      elseif n - stepF > 120 then
        step = "noland"; stepF = n
        L.log(string.format("E NOLAND f=%d T0=%04X TA=%04X SW=%08X", n, t0, ta, rd32(eb)))
      end
    elseif step == "landed" then
      wr32(eb, rd32(eb) | B9)
      if n - stepF >= 60 then
        step = "off"; stepF = n
        L.log(string.format("E CLEAR f=%d T0=%04X TA=%04X", n, t0, ta))
      end
    elseif step == "noland" then
      wr32(eb, rd32(eb) | B9)
      if t0 ~= baseT0 or ta ~= baseTA then
        landF = n; step = "landed"; stepF = n
        L.log(string.format("E LAND-LATE f=%d T0=%04X T2=%04X TA=%04X SW=%08X", n, t0, t2, ta, rd32(eb)))
      elseif n - stepF > 240 then
        step = "giveup"; stepF = n
        L.log(string.format("E GIVEUP f=%d T0=%04X TA=%04X SW=%08X", n, t0, ta, rd32(eb)))
      end
    elseif step == "off" then
      wr32(eb, rd32(eb) & ~B9)
      if t0 == baseT0 and ta == baseTA then
        step = "returned"; stepF = n
        L.log(string.format("E RETURN f=%d T0=%04X TA=%04X (base restored)", n, t0, ta))
      elseif n - stepF > 120 then
        step = "noreturn"; stepF = n
        L.log(string.format("E NORETURN f=%d T0=%04X TA=%04X SW=%08X", n, t0, ta, rd32(eb)))
      end
    end
    if (step == "returned" or step == "giveup" or step == "noreturn")
        and n - stepF > 30 then
      L.log(string.format("E END f=%d X=%d landF=%d", n, X, landF))
      phase = "done"; return
    end
    L.log(string.format(("E %s f=%d SPD=%04X SIDE=%d TC=%08X " ..
      "e0:T0=%04X T2=%04X TA=%04X SW=%08X e4:T0=%04X TA=%04X GB0=%08X GB1=%08X"),
      step, n, rd16(SPD), rd16(SIDE), rd32(TC + 4 * rd16(SIDE)),
      t0, t2, ta, rd32(eb),
      rd16(TRI + 68 * CTRL), rd16(TRI + 68 * CTRL + 0xA),
      rd32(0x800F49F8 + 4 * ENEMY), rd32(0x800F49F8 + 40 + 4 * ENEMY)))
  end))
end
