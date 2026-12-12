-- Cold-boot battle-region survival probe (heartbeat + battle state, NO watchpoint).
-- The d3_junon STATE-RESTORE (--state-in) runs froze at ~f2200 under --debugger - the
-- findings doc attributes it to "the interpreter chokes on this battle region." This
-- cold-boots Disc 1 fresh and routes (route_ext) to the opening battle (~f17880) to test
-- whether --debugger survives a battle region reached by COLD BOOT instead. The viability
-- probe (probe_ffwd_cold.lua) proved cold boot survives to f3000; this pushes past f17880.
-- Heartbeat + mode/menu/pause every 30 frames. No watchpoint => guaranteed speed, so a
-- stall here is a real freeze, not watchpoint cost.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local hw = ffi.cast("uint16_t*", mem)
local function hi(a) return (a - 0x80000000) / 2 end
L.on_frame(function(n)
	if n == 1 or n % 30 == 0 then
		L.log(string.format("F %d mode=%04x menu=%04x pause=%04x",
			n, hw[hi(0x800F7DAA)], hw[hi(0x800F3896)], hw[hi(0x800F7DE8)]))
	end
end)