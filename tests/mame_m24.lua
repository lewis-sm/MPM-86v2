-- MAME's m24 driver (tools/test86.py --emulator mame --machine m24): the BIOS stops at "Select Alternate CPU (y/n)?"
-- (the optional Z8000 board). Answer n once it is waiting.
local pressed = false
emu.register_frame_done(function()
  if not pressed and manager.machine.time:as_double() >= 25 then
    pressed = true
    manager.machine.natkeyboard:post("n")
  end
end)
