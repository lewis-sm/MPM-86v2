# 09: A second console (`nconsoles` 2)

**What to build:** The system runs two consoles on the PC1640. The user can switch between them from the keyboard, each console has its own screen contents and input, and a different command can run on each at the same time. The design should make adding more consoles a matter of changing a number where that is practical.

**Blocked by:** 01

**Status:** ready-for-agent

**Priority:** normal

- [ ] Two consoles exist with a keyboard switch; each keeps its screen and pending input while hidden
- [ ] A long-running command on one console does not stop the other from taking input
- [ ] An unattended test drives both consoles (the autotype feature can target a console) and passes
- [ ] The notes say what a third and further consoles would need (screen pages, buffers, switch keys) and whether we are confident enough to build them (feeds ticket 10)
