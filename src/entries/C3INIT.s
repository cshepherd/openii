* C3INIT ($C300): PR#3 / IN#3 entry.  BIT of the BVS opcode below ($70)
* sets V without depending on any other memory.  (TRM87 p.48-49)
            BIT   C3VFLAG
C3VFLAG     BVS   C3GO
