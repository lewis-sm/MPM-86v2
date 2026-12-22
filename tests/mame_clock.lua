-- MAME's PC1640 (tools/test86.py --emulator mame), run as the autoboot script. Two things MAME does not do for us:
-- 1. A blank NVRAM leaves the clock chip (MC146818) at 1 January 1980, 00:00, and the BIOS and so the XIOS take that as
--    the date. Set the chip to the host's date and time, as 86Box does.
-- 2. The null modem on the serial port has a baud rate of its own (9600), which must be the program's: the Kermit suites
--    use 1200 (docs/kermit.md). The harness passes it in MPM_MAME_BAUD; the default is 9600.
local done = false
emu.register_frame_done(function()
  if done then return end
  done = true
  local io = manager.machine.devices[":ic120"].spaces["io"]
  local function reg(r, v) io:write_u8(0x70, r); io:write_u8(0x71, v) end
  local function bcd(n) return (n // 10) * 16 + n % 10 end
  local d = os.date("*t")
  reg(0x0b, 0x82)                     -- SET: stop updates while the time is written (24 hour, BCD)
  reg(0x00, bcd(d.sec)); reg(0x02, bcd(d.min)); reg(0x04, bcd(d.hour))
  reg(0x06, d.wday); reg(0x07, bcd(d.day)); reg(0x08, bcd(d.month)); reg(0x09, bcd(d.year % 100))
  reg(0x0b, 0x02)                     -- run again

  local baud = os.getenv("MPM_MAME_BAUD")
  local values = {["300"] = 2, ["1200"] = 4, ["2400"] = 5, ["4800"] = 6, ["9600"] = 7}   -- MAME's RS232 baud settings
  if baud and values[baud] then
    for tag, port in pairs(manager.machine.ioport.ports) do
      if tag:find("RS232_[TR]XBAUD") then
        for _, field in pairs(port.fields) do field.user_value = values[baud] end
      end
    end
  end
end)
