* PASCALID ($C30B-$C310): Pascal 1.1 protocol bytes (TRM87 Tables 3-9,
* 6-6, 6-7): generic signature $01, device class $88 (80-column), then the
* offsets of PINIT, PREAD, PWRITE and PSTATUS in this page.
            DB    $01,$88
            DB    <PINIT3,<PREAD3,<PWRITE3,<PSTAT3
