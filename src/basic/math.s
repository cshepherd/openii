*----------------------------------------------------------------------
* FLOATING POINT MATH PACKAGE CONFIGURATION.
*----------------------------------------------------------------------
* THROUGHOUT THE MATH PACKAGE.
* THE FLOATING POINT FORMAT IS AS FOLLOWS:
* 
* THE SIGN IS THE FIRST BIT OF THE MANTISSA.
* THE MANTISSA IS 24 BITS LONG.
* THE BINARY POINT IS TO THE LEFT OF THE MSB.
* NUMBER = MANTISSA * 2 ^ EXPONENT.
* THE MANTISSA IS POSITIVE WITH A ONE ASSUMED TO BE WHERE THE SIGN BIT IS.
* THE SIGN OF THE EXPONENT IS THE FIRST BIT OF THE EXPONENT.
* THE EXPONENT IS STORED IN EXCESS 200, I.E. WITH A BIAS OF +200.
* SO, THE EXPONENT IS A SIGNED 8-BIT NUMBER WITH 200 ADDED TO IT.
* AN EXPONENT OF ZERO MEANS THE NUMBER IS ZERO.
* THE OTHER BYTES MAY NOT BE ASSUMED TO BE ZERO.
* TO KEEP THE SAME NUMBER IN THE FAC WHILE SHIFTING,
* 	TO SHIFT RIGHT, EXP:=EXP+1
* 	TO SHIFT LEFT,	EXP:=EXP-1
* 
* IN MEMORY THE NUMBER LOOKS LIKE THIS:
* 	[THE EXPONENT AS A SIGNED NUMBER +200]
* 	[THE SIGN BIT IN 7, BITS 2-8 OF MANTISSA ARE IN BITS 6-0].
* 		(REMEMBER BIT 1 OF MANTISSA IS ALWAYS A ONE.)
* 	[BITS 9-16 OF THE MANTISSA]
* 	[BITS 17-24] OF THE MANTISSA]
* 
* ARITHMETIC ROUTINE CALLING CONVENTIONS:
* 
* FOR ONE ARGUMENT FUNCTIONS:
* 	THE ARGUMENT IS IN THE FAC.
* 	THE RESULT IS LEFT IN THE FAC.
* FOR TWO ARGUMENT OPERATIONS:
* 	THE FIRST ARGUMENT IS IN ARG (ARGEXP,HO,MO,LO AND ARGSGN).
* 	THE SECOND ARGUMENT IS IN THE FAC.
* 	THE RESULT IS LEFT IN THE FAC.
* 
* THE "T" ENTRY POINTS TO THE TWO-ARGUMENT OPERATIONS HAVE BOTH ARGUMENTS
* SETUP IN THE RESPECTIVE REGISTERS. BEFORE CALLING ARG MAY HAVE BEEN
* POPPED OFF THE STACK AND INTO ARG, FOR EXAMPLE.
* THE OTHER ENTRY POINT ASSUMES [Y,A] POINTS TO THE ARGUMENT
* SOMEWHERE IN MEMORY. IT IS UNPACKED INTO ARG BY "CONUPK".
* 
* ON THE STACK, THE SGN IS PUSHED ON FIRST, THE LO,MO,HO AND FINALLY EXP.
* NOTE ALL THINGS ARE KEPT UNPACKED IN ARG, FAC AND ON THE STACK.
* 
* IT IS ONLY WHEN SOMETHING IS STORED AWAY THAT IT IS PACKED TO FOUR
* BYTES. THE UNPACKED FORMAT HAS A SGN BYTE REFLECTING THE SIGN OF THE
* NUMBER (POSITIVE=0, NEGATIVE=-1) A HO,MO AND LO WITH THE HIGH BIT
* OF THE HO TURNED ON. THE EXP IS THE SAME AS STORED FORMAT.
* THIS IS DONE FOR SPEED OF OPERATION.
* %

*----------------------------------------------------------------------
* FLOATING POINT ADDITION AND SUBTRACTION.
*----------------------------------------------------------------------
FADDH       LDA   #<FHALF                ; ENTRY TO ADD 1/2.
            LDY   #>FHALF
            JMP   FADD                   ; UNPACK AND GO ADD IT.
*@unit
FSUB        JSR   CONUPK                 ; UNPACK ARGUMENT INTO ARG.
FSUBT       LDA   FACSGN
            EOR   #$FF                   ; COMPLEMENT IT.
            STA   FACSGN
            EOR   ARGSGN                 ; COMPLEMENT ARISGN.
            STA   ARISGN
            JMP   FADDL                  ; [Y]=ARGEXP..
ZSTORD      EQU   STORDO
*@unit
FADD5       JSR   SHIFTR                 ; DO A LONG SHIFT.
            BCC   FADD4                  ; CONTINUE WITH ADDITION.
FADD        JSR   CONUPK
FADDL       LDA   FACEXP                 ; SET CODES ON FACEXP.  OpenII: $E7C1
FADDT       BNE   JCC11                  ; IF FAC=0, RESULT IS IN ARG.
            JMP   MOVFA
JCC11
            LDX   FACOV
            STX   OLDOV
            LDX   #ARGEXP                ; DEFAULT IS SHIFT ARGUMENT.
            LDA   ARGEXP                 ; IF ARG=0, FAC IS RESULT.
FADDC       TAY                          ; ALSO COPY ACCA INTO ACCY.
            BNE   FADDNZ                 ; OpenII: ZERRTS is in another unit
            RTS                          ; RETURN.
FADDNZ      SEC
            SBC   FACEXP
            BEQ   FADD4                  ; NO SHIFTING.
            BCC   FADDA                  ; BR IF ARGEXP.LT.FACEXP.
            STY   FACEXP                 ; RESULTING EXPONENT.
            LDY   ARGSGN                 ; SINCE ARG IS BIGGER, IT'S
            STY   FACSGN                 ; SIGN IS SIGN OF RESULT.
            EOR   #$FF                   ; SHIFT A NEGATIVE NUMBER OF PLACES.
            ADC   #$00                   ; COMPLETE NEGATION. W/ C=1.
            LDY   #$00                   ; ZERO OLDOV.
            STY   OLDOV
            LDX   #FAC                   ; SHIFT THE FAC INSTEAD.
            BNE   FADD1
FADDA       LDY   #$00
            STY   FACOV
FADD1       CMP   #$F9                   ; FOR SPEED AND NECESSITY.  GETS
* MOST LIKELY CASE TO SHIFTR FASTEST
* AND ALLOWS SHIFTING OF NEG NUMS
* BY "QINT".
            BMI   FADD5                  ; SHIFT BIG.
            TAY
            LDA   FACOV                  ; SET FACOV.
            LSR   $01,X                  ; GETS 0 IN MOST SIG BIT.
            JSR   ROLSHF                 ; DO THE ROLLING.
FADD4       BIT   ARISGN                 ; GET RESULTING SIGN.
            BPL   FADD2                  ; IF POSITIVE, ADD.
* CARRY IS CLEAR.
FADD3       LDY   #FACEXP
            CPX   #ARGEXP                ; FAC IS BIGGER.
            BEQ   SUBIT
            LDY   #ARGEXP                ; ARG IS BIGGER.
SUBIT       SEC
            EOR   #$FF
            ADC   OLDOV
            STA   FACOV
            LDA   {$03+ADDPRC},Y
            SBC   {$03+ADDPRC},X
            STA   FACLO
            LDA   {$02+ADDPRC},Y
            SBC   {$02+ADDPRC},X
            STA   FACMO
            LDA   $02,Y
            SBC   $02,X
            STA   FACMOH
            LDA   $01,Y
            SBC   $01,X
            STA   FACHO
FADFLT      BCC   FADNEG                 ; HERE IF SIGNS DIFFER. IF CARRY,
* FAC IS SET OK.  OpenII: the negation is after ZEROML, so that NORMAL is on
* $E82E (basic.corpus.035 answer 4: pirates calls it).  NORMAL: FAC
* ($9D-$A1, $AC) normalized; A = the exponent, N and Z from it, Y $00, C
* clear, X = the first non-zero mantissa byte as it came in; or a zero FAC
* ($9D and FACSGN $00), A $00, Z and C set.
NORMAL      LDY   #$00
            TYA
            CLC
NORM3       LDX   FACHO
            BNE   NORM1
            LDX   {FACHO+$01}            ; SHIFT 8 BITS AT A TIME FOR SPEED.
            STX   FACHO
            LDX   {FACMOH+$01}
            STX   FACMOH
            LDX   {FACMO+$01}
            STX   FACMO
            LDX   FACOV
            STX   FACLO
            STY   FACOV
            ADC   #$08
            CMP   #{{$08*ADDPRC}+$18}
            BNE   NORM3
ZEROFC      LDA   #$00                   ; NOT NEED BY NORMAL BUT BY OTHERS.
ZEROF1      STA   FACEXP                 ; NUMBER MUST BE ZERO.
ZEROML      STA   FACSGN                 ; MAKE SIGN POSITIVE.
            RTS                          ; ALL DONE.
FADNEG      JSR   NEGFAC                 ; NEGATE [FAC].
            BRA   NORMAL
FADD2       ADC   OLDOV
            STA   FACOV
            LDA   FACLO
            ADC   ARGLO
            STA   FACLO
            LDA   FACMO
            ADC   ARGMO
            STA   FACMO
            LDA   FACMOH
            ADC   ARGMOH
            STA   FACMOH
            LDA   FACHO
            ADC   ARGHO
            STA   FACHO
            BRA   SQUEEZ                 ; GO ROUND IF SIGNS SAME.
NORM2       ADC   #$01                   ; DECREMENT SHIFT COUNT.
            ASL   FACOV                  ; SHIFT ALL LEFT ONE BIT.
            ROL   FACLO
            ROL   FACMO
            ROL   FACMOH
            ROL   FACHO
NORM1       BPL   NORM2                  ; IF MSB=0 SHIFT AGAIN.
            SEC
            SBC   FACEXP
            BCS   ZEROFC
            EOR   #$FF
            ADC   #$01                   ; COMPLEMENT.
            STA   FACEXP
SQUEEZ      BCC   RNDRTS                 ; BITS TO SHIFT?
RNDSHF      INC   FACEXP
            BEQ   OVERR
            ROR   FACHO
            ROR   FACMOH
            ROR   FACMO
            ROR   FACLO
            ROR   FACOV
RNDRTS      RTS                          ; ALL DONE ADDING.
NEGFAC      LDA   FACSGN                 ; COMPLEMENT FAC	 ENTIRELY.
            EOR   #$FF
            STA   FACSGN
NEGFCH      LDX   #{FACLO-FACHO}         ; COMPLEMENT JUST THE NUMBER.
:byte       LDA   FACHO,X                ; OpenII: FACHO..FACLO by a loop
            EOR   #$FF                   ;   (room); X is $FF after.
            STA   FACHO,X
            DEX
            BPL   :byte
            LDA   FACOV
            EOR   #$FF
            STA   FACOV
            INC   FACOV
            BNE   INCFRT
INCFAC      INC   FACLO
            BNE   INCFRT
            INC   FACMO
            BNE   INCFRT                 ; IF NO CARRY, RETURN.
            INC   FACMOH
            BNE   INCFRT
            INC   FACHO                  ; CARRY INCREMENT.
INCFRT      RTS
OVERR       LDX   #ERROV
            JMP   ERROR                  ; TELL USER.
*@unit
* "SHIFTR" SHIFTS [X+1:X+3] [-ACCA]  BITS RIGHT.
* SHIFTS BYTES TO START WITH IF POSSIBLE.
MULSHF      LDX   #{RESHO-$01}           ; ENTRY POINT FOR MULTIPLIER.
SHFTR2      LDY   {$03+ADDPRC},X         ; SHIFT BYTES FIRST.
            STY   FACOV
            LDY   $03,X
            STY   $04,X
            LDY   $02,X                  ; GET MO.
            STY   $03,X                  ; STORE LO.
            LDY   $01,X                  ; GET HO.
            STY   $02,X                  ; STORE MO.
            LDY   BITS
            STY   $01,X                  ; STORE HO.
SHIFTR      ADC   #$08
            BMI   SHFTR2
            BEQ   SHFTR2
            SBC   #$08                   ; C CAN BE EITHER 1,0 AND IT WORKS.
            TAY
            LDA   FACOV
            BCS   SHFTRT                 ; EQUIV TO BEQ HERE.
SHFTR3      ASL   $01,X
            BCC   SHFTR4
            INC   $01,X
SHFTR4      ROR   $01,X
            ROR   $01,X                  ; YES, TWO OF THEM.
ROLSHF
            ROR   $02,X
            ROR   $03,X
            ROR   $04,X                  ; ONE MO TIME.
            ROR                          ; ROTATE ARGUMENT 1 BIT RIGHT.
SHFTR7      INY
* OpenII: SHFTR8 is $E90F's target (basic.corpus.014 answer 1): Z set,
* return with C cleared; else shift [X+1:X+4] and A right -Y bits.
SHFTR8      BNE   SHFTR3                 ; $$$ ( MOST EXPENSIVE ! )
SHFTRT      CLC                          ; CLEAR OUTPUT OF FACOV.
            RTS
*@unit
*@at $E913
* OpenII: 1.0 is held at $E913: a compiled Applesoft program (mastertype2)
* takes its loops' step from there.  EXPCON's 1.0 cannot stand in for it.
FONE        DB    $81                    ; 1.0
            DB    $00
            DB    $00
            DB    $00
            DB    $00
*@unit

*----------------------------------------------------------------------
* NATURAL LOG FUNCTION.
*----------------------------------------------------------------------
* CALCULATION IS BY:
* LN(F*2^N)=(N+LOG2(F))*LN(2)
* AN APPROXIMATION POLYNOMIAL IS USED TO CALCULATE LOG2(F).
* CONSTANTS USED BY LOG:
LOGCN2      DB    $03                    ; DEGREE-1
            DB    $7F                    ; .43425594188
            DB    $5E
            DB    $56
            DB    $CB
            DB    $79
            DB    $80                    ; .57658454134
            DB    $13
            DB    $9B
            DB    $0B
            DB    $64
            DB    $80                    ; .96180075921
            DB    $76
            DB    $38
            DB    $93
            DB    $16
            DB    $82                    ; 2.8853900728
            DB    $38
            DB    $AA
            DB    $3B
            DB    $20
SQRHLF      DB    $80                    ; SQR(0.5)
            DB    $35
            DB    $04
            DB    $F3
            DB    $34
SQRTWO      DB    $81                    ; SQR(2.0)
            DB    $35
            DB    $04
            DB    $F3
            DB    $34
NEGHLF      DB    $80                    ; -1/2
            DB    $80
            DB    $00
            DB    $00
            DB    $00
LOG2        DB    $80                    ; LN(2)
            DB    $31
            DB    $72
            DB    $17
            DB    $F8
LOG         JSR   SIGN                   ; IS IT POSITIVE?
            BEQ   LOGERR
            BPL   LOG1
LOGERR      JMP   FCERR                  ; CAN'T TOLERATE NEG OR ZERO.
LOG1        LDA   FACEXP                 ; GET EXPONENT INTO ACCA.
            SBC   #$7F                   ; REMOVE BIAS. (CARRY IS OFF)
            PHA                          ; SAVE AWHILE.
            LDA   #$80
            STA   FACEXP                 ; RESULT IS FAC IN RANGE [0.5,1].
            LDA   #<SQRHLF               ; GET POINTER TO SQR(0.5).
            LDY   #>SQRHLF
* CALCULATE (F-SQR(.5))/(F+SQR(.5))
            JSR   FADD                   ; ADD TO FAC.
            LDA   #<SQRTWO               ; GET SQR(2.).
            LDY   #>SQRTWO
            JSR   FDIV
            LDA   #<FONE
            LDY   #>FONE
            JSR   FSUB
            LDA   #<LOGCN2
            LDY   #>LOGCN2
            JSR   POLYX                  ; EVALUATE APPROXIMATION POLYNOMIAL.
            LDA   #<NEGHLF               ; ADD IN LAST CONSTANT.
            LDY   #>NEGHLF
            JSR   FADD
            PLA                          ; GET EXPONENT BACK.
            JSR   FINLOG                 ; ADD IT IN.
MULLN2      LDA   #<LOG2                 ; MULTIPLY RESULT BY LOG(2.0).
            LDY   #>LOG2
* JMP	FMULT		;MULTIPLY TOGETHER.

*----------------------------------------------------------------------
* FLOATING MULTIPLICATION AND DIVISION.
*----------------------------------------------------------------------
* MULTIPLICATION		FAC:=ARG*FAC.
FMULT       JSR   CONUPK                 ; UNPACK THE CONSTANT INTO ARG FOR USE.
FMULTT      BNE   JCC12                  ; IF FAC=0, RETURN. FAC IS SET.
            JMP   MULTRT
JCC12
            JSR   MULDIV                 ; FIX UP THE EXPONENTS.
            STZ   RESHO                  ; TO CLEAR RESULT.
            STZ   RESMOH
            STZ   RESMO
            STZ   RESLO
            LDA   FACOV
            JSR   MLTPLY
            LDA   FACLO                  ; MLTPLY ARG BY FACLO.
            JSR   MLTPLY
            LDA   FACMO                  ; MLTPLY ARG BY FACMO.
            JSR   MLTPLY
            LDA   FACMOH
            JSR   MLTPLY
            LDA   FACHO                  ; MLTPLY ARG BY FACHO.
            JSR   MLTPL1
            JMP   MOVFR                  ; MOVE RESULT INTO FAC,
*@unit
* NORMALIZE RESULT, AND RETURN.
MLTPLY      BNE   JCC13                  ; SHIFT RESULT RIGHT 1 BYTE.
            JMP   MULSHF
JCC13
MLTPL1      LSR
            ORA   #$80
MLTPL2      TAY
            BCC   MLTPL3                 ; IT MULT BIT=0, JUST SHIFT.
            CLC
            LDA   RESLO
            ADC   ARGLO
            STA   RESLO
            LDA   RESMO
            ADC   ARGMO
            STA   RESMO
            LDA   RESMOH
            ADC   ARGMOH
            STA   RESMOH
            LDA   RESHO
            ADC   ARGHO
            STA   RESHO
MLTPL3      ROR   RESHO
            ROR   RESMOH
            ROR   RESMO
            ROR   RESLO
            ROR   FACOV                  ; SAVE FOR ROUNDING.
            TYA
            LSR                          ; CLEAR MSB SO WE GET A CLOSER TO 0.
            BNE   MLTPL2                 ; SLOW AS A TURTLE !
MULTRT      RTS
*@unit
* ROUTINE TO UNPACK MEMORY INTO ARG.
CONUPK      STA   INDEX1
            STY   {INDEX1+$01}
            LDY   #{$03+ADDPRC}
CONUPY      LDA   (INDEX1),Y             ; OpenII: $E9E9's (basic.corpus.006)
            STA   ARGLO
            DEY
            LDA   (INDEX1),Y
            STA   ARGMO
            DEY
            LDA   (INDEX1),Y
            STA   ARGMOH
            DEY
            LDA   (INDEX1),Y
            STA   ARGSGN
            EOR   FACSGN
            STA   ARISGN
            LDA   ARGSGN
            ORA   #$80
            STA   ARGHO
            DEY
            LDA   (INDEX1),Y
            STA   ARGEXP
            LDA   FACEXP                 ; SET CODES OF FACEXP.
            RTS
*@unit
* CHECK SPECIAL CASES AND ADD EXPONENTS FOR FMULT, FDIV.
MULDIV      LDA   ARGEXP                 ; EXP OF ARG=0?
MLDEXP      BEQ   ZEREMV                 ; SO WE GET ZERO EXPONENT.
            CLC
            ADC   FACEXP                 ; RESULT IS IN ACCA.
            BCC   TRYOFF                 ; FIND [C] XOR [N].
            BMI   GOOVER                 ; OVERFLOW IF BITS MATCH.
            CLC
            DB    $2C                    ; SKIP2: BIT opcode skips
TRYOFF      BPL   ZEREMV                 ; UNDERFLOW.
            ADC   #$80                   ; ADD BIAS.
            STA   FACEXP
            BNE   JCC14                  ; ZERO THE REST OF IT.
            JMP   ZEROML
JCC14
            LDA   ARISGN
            STA   FACSGN                 ; ARISGN IS RESULT'S SIGN.
            RTS                          ; DONE.
MLDVEX      LDA   FACSGN                 ; GET SIGN.
            EOR   #$FF                   ; COMPLEMENT IT.
            BMI   GOOVER
ZEREMV      PLA                          ; GET ADDR OFF STACK.
            PLA
            JMP   ZEROFC                 ; UNDERFLOW.
GOOVER      JMP   OVERR                  ; OVERFLOW.
* MULTIPLY FAC BY 10.
MUL10       JSR   MOVAF                  ; COPY FAC INTO ARG.
            TAX
            BEQ   MUL10R                 ; IF [FAC]=0, GOT ANSWER.
            CLC
            ADC   #$02                   ; AUGMENT EXP BY 2.
            BCS   GOOVER                 ; OVERFLOW.
FINML6      LDX   #$00
            STX   ARISGN                 ; SIGNS ARE SAME.
            JSR   FADDC                  ; ADD TOGETHER.
            INC   FACEXP                 ; MULTIPLY BY TWO.
            BEQ   GOOVER                 ; OVERFLOW.
MUL10R      RTS
* DIVIDE FAC BY 10.
TENZC       DB    $84
            DB    $20
            DB    $00
            DB    $00
            DB    $00
DIV10       JSR   MOVAF                  ; MOVE FAC TO ARG.
            LDA   #<TENZC                ; POINT TO CONSTANT OF 10.0
            LDY   #>TENZC
            LDX   #$00                   ; SIGNS ARE BOTH POSITIVE.
FDIVF       STX   ARISGN
            JSR   MOVFM                  ; PUT IT INTO FAC.
            JMP   FDIVT                  ; OpenII: 3 bytes, so MUL10, FDIV and
*                                          FDIVT fall on $EA39, $EA66, $EA69
FDIV        JSR   CONUPK                 ; UNPACK CONSTANT.
FDIVT       BEQ   DV0ERR                 ; CAN'T DIVIDE BY ZERO !
* (NOT ENOUGH ROOM TO STORE RESULT.)
            JSR   ROUND                  ; TAKE FACOV INTO ACCT IN FAC.
            LDA   #$00                   ; NEGATE FACEXP.
            SEC
            SBC   FACEXP
            STA   FACEXP
            JSR   MULDIV                 ; FIX UP EXPONENTS.
            INC   FACEXP                 ; SCALE IT RIGHT.
            BEQ   GOOVER                 ; OVERFLOW.
            LDX   #{$FD-ADDPRC}          ; SETUP PROCEDURE.
            LDA   #$01
DIVIDE                                   ; THIS IS THE BEST CODE IN THE WHOLE PILE.
            LDY   ARGHO                  ; SEE WHAT RELATION HOLDS.
            CPY   FACHO
            BNE   SAVQUO                 ; [C]=0,1. N(C=0)=0.
            LDY   ARGMOH
            CPY   FACMOH
            BNE   SAVQUO
            LDY   ARGMO
            CPY   FACMO
            BNE   SAVQUO
            LDY   ARGLO
            CPY   FACLO
SAVQUO      PHP
            ROL                          ; SAVE RESULT.
            BCC   QSHFT                  ; IF NOT DONE, CONTINUE.
            INX
            STA   RESLO,X
            BEQ   LD100
            BPL   DIVNRM                 ; NOTE THIS REQ 1 MO RAM THEN NECESS.
            LDA   #$01
QSHFT       PLP                          ; RETURN CONDITION CODES.
            BCS   DIVSUB                 ; FAC .LE. ARG.
SHFARG      ASL   ARGLO                  ; SHIFT ARG ONE PLACE LEFT.
            ROL   ARGMO
            ROL   ARGMOH
            ROL   ARGHO
            BCS   SAVQUO                 ; SAVE A RESULT OF ONE FOR THIS POSITION
* AND DIVIDE.
            BMI   DIVIDE                 ; IF MSB ON, GO DECIDE WHETHER TO SUB.
            BPL   SAVQUO
DIVSUB      TAY                          ; NOTICE C MUST BE ON HERE.
            LDA   ARGLO
            SBC   FACLO
            STA   ARGLO
            LDA   ARGMO
            SBC   FACMO
            STA   ARGMO
            LDA   ARGMOH
            SBC   FACMOH
            STA   ARGMOH
            LDA   ARGHO
            SBC   FACHO
            STA   ARGHO
            TYA
            BRA   SHFARG
LD100       LDA   #$40                   ; ONLY WANT TWO MORE BITS.
            BNE   QSHFT                  ; ALWAYS BRANCHES.
DIVNRM      ASL                          ; GET LAST TWO BITS INTO MSB AND B6.
            ASL
            ASL
            ASL
            ASL
            ASL
            STA   FACOV
            PLP                          ; TO GET GARBAGE OFF STACK.
            JMP   MOVFR                  ; MOVE RESULT INTO FAC, THEN
* NORMALIZE RESULT AND RETURN.
DV0ERR      LDX   #ERRDV0
            JMP   ERROR
*@unit

*----------------------------------------------------------------------
* FLOATING POINT MOVEMENT ROUTINES.
*----------------------------------------------------------------------
* MOVE RESULT TO FAC.
MOVFR       LDA   RESHO
            STA   FACHO
            LDA   RESMOH
            STA   FACMOH
            LDA   RESMO
            STA   FACMO
            LDA   RESLO                  ; MOVE LO AND SGN.
            STA   FACLO
            JMP   NORMAL                 ; ALL DONE.
*@unit
* MOVE MEMORY INTO FAC (UNPACKED).
MOVFM       STA   INDEX1
MOVFMN      STY   {INDEX1+$01}           ; OpenII: $EAFB (basic.corpus.036)
            LDY   #{$03+ADDPRC}
            LDA   (INDEX1),Y
            STA   FACLO
            DEY
            LDA   (INDEX1),Y
            STA   FACMO
            DEY
            LDA   (INDEX1),Y
            STA   FACMOH
            DEY
            LDA   (INDEX1),Y
            STA   FACSGN
            ORA   #$80
            STA   FACHO
            DEY
            LDA   (INDEX1),Y
            STA   FACEXP                 ; LEAVE SWITCHES SET ON EXP.
            STY   FACOV
            RTS
*@unit
* MOVE NUMBER FROM FAC TO MEMORY.
MOV2F       LDX   #TEMPF2
            DB    $2C                    ; SKIP2: BIT opcode skips
MOV1F       LDX   #TEMPF1
MOVML       LDY   #$00
            BEQ   MOVMF                  ; ALWAYS BRANCHES.
MOVVF       LDX   FORPNT
            LDY   {FORPNT+$01}
MOVMF       JSR   ROUND
            STX   INDEX1
            STY   {INDEX1+$01}
MOVMFI      LDY   #{$03+ADDPRC}          ; OpenII: $EB32, at INDEX unrounded
            LDA   FACLO
            STA   (INDEX),Y
            DEY
            LDA   FACMO
            STA   (INDEX),Y
            DEY
            LDA   FACMOH
            STA   (INDEX),Y
            DEY
            LDA   FACSGN                 ; INCLUDE SIGN IN HO.
            ORA   #$7F
            AND   FACHO
            STA   (INDEX),Y
            DEY
            LDA   FACEXP
            STA   (INDEX),Y
            STY   FACOV                  ; ZERO IT SINCE ROUNDED.
            RTS                          ; [Y]=0.
*@unit
* MOVE ARG INTO FAC.
MOVFA       LDA   ARGSGN
MOVFA1      STA   FACSGN
            LDX   #{$04+ADDPRC}
MOVFAL      LDA   {ARGEXP-$01},X
            STA   {FACEXP-$01},X
            DEX
            BNE   MOVFAL
            STX   FACOV
            RTS
*@unit
* MOVE FAC INTO ARG.
MOVAF       JSR   ROUND
MOVEF       LDX   #{$05+ADDPRC}
MOVAFL      LDA   {FACEXP-$01},X
            STA   {ARGEXP-$01},X
            DEX
            BNE   MOVAFL
            STX   FACOV                  ; ZERO IT SINCE ROUNDED.
MOVRTS      RTS
ROUND       LDA   FACEXP                 ; ZERO?
            BEQ   MOVRTS                 ; YES. DONE ROUNDING.
            ASL   FACOV                  ; ROUND?
            BCC   MOVRTS                 ; NO. MSB OFF.
INCRND      JSR   INCFAC                 ; YES, ADD ONE TO LSB(FAC).
            BNE   MOVRTS                 ; NO CARRY MEANS DONE.
            JMP   RNDSHF                 ; SQUEEZ MSB IN AND RTS.
*@unit
* NOTE [C]=1 SINCE INCFAC DOESNT TOUCH C.

*----------------------------------------------------------------------
* SIGN, SGN, FLOAT, NEG, ABS.
*----------------------------------------------------------------------
* PUT SIGN OF FAC IN ACCA.
SIGN        LDA   FACEXP
            BEQ   SIGNRT                 ; IF NUMBER IS ZERO, SO IS RESULT.
FCSIGN      LDA   FACSGN
FCOMPS      ROL
            LDA   #$FF                   ; ASSUME NEGATIVE.
            BCS   SIGNRT
            LDA   #$01                   ; GET +1.
SIGNRT      RTS
* SGN FUNCTION.
SGN         JSR   SIGN
* FLOAT THE SIGNED INTEGER IN ACCA.
FLOAT       STA   FACHO                  ; PUT [ACCA] IN HIGH ORDER.
            STZ   {FACHO+$01}
            LDX   #$88                   ; GET THE EXPONENT.
* FLOAT THE SIGNED NUMBER IN FAC.  OpenII: entered with A = FACHO (FLOAT
* and GIVAYF both have it there), so the carry comes from A, and the BIT #
* skips FLTPOS's SEC.
FLOATS      EOR   #$FF
            ASL                          ; GET COMP OF SIGN IN CARRY.
            DB    $89                    ; BIT #: skips the SEC (C kept)
* OpenII: FLTPOS ($EB9D): $9E-$9F as an unsigned 16-bit number, X the
* exponent ($90 for the value itself), always positive (basic.corpus.032
* answer 2).
FLTPOS      SEC
FLOATC      LDA   #$00                   ; ZERO [ACCA] BUT NOT CARRY.
            STA   FACLO
            STA   FACMO
FLOATB      STX   FACEXP
            STA   FACOV
            STA   FACSGN
            JMP   FADFLT
* OpenII: two spare bytes, so that with SIGN on $EB82 ABS is on $EBAF and
* FCOMP on $EBB2.
            DS    2
* ABSOLUTE VALUE OF FAC.  OpenII: ABS ($EBAF): FACSGN $A2 shifted right, its
* bit 0 into C, N clear, Z from the result; A, X, Y and V kept
* (basic.corpus.035 answer 2: TELLSTAR calls it).
ABS         LSR   FACSGN
            RTS

*----------------------------------------------------------------------
* COMPARE TWO NUMBERS.
*----------------------------------------------------------------------
* A=1 IF ARG .LT. FAC.
* A=0 IF ARG=FAC.
* A=-1 IF ARG .GT. FAC.
FCOMP       STA   INDEX2
FCOMPN      STY   {INDEX2+$01}
            LDY   #$00
FCOMPY      LDA   (INDEX2),Y             ; HAS ARGEXP.  OpenII: $EBB8
            INY                          ; BUMP PNTR UP.
            TAX                          ; SAVE A IN X AND RESET CODES.
            BEQ   SIGN
            LDA   (INDEX2),Y
            EOR   FACSGN                 ; SIGNS THE SAME.
            BMI   FCSIGN                 ; SIGNS DIFFER SO RESULT IS
* SIGN OF FAC AGAIN.
FOUTCP      CPX   FACEXP
            BNE   FCOMPC
            LDA   (INDEX2),Y
            ORA   #$80
            CMP   FACHO
            BNE   FCOMPC
            INY
            LDA   (INDEX2),Y
            CMP   FACMOH
            BNE   FCOMPC
            INY
            LDA   (INDEX2),Y
            CMP   FACMO
            BNE   FCOMPC
            INY
            LDA   #$7F
            CMP   FACOV
            LDA   (INDEX2),Y
            SBC   FACLO                  ; GET ZERO IF EQUAL.
            BEQ   QINTRT
FCOMPC      LDA   FACSGN
            BCC   FCOMPD
            EOR   #$FF
FCOMPD      JMP   FCOMPS                 ; A PART OF SIGN SETS ACCA UP.
*                                          OpenII: JMP, so INT is on $EC23

*----------------------------------------------------------------------
* GREATEST INTEGER FUNCTION.
*----------------------------------------------------------------------
* QUICK GREATEST INTEGER FUNCTION.
* LEAVES INT(FAC) IN FACHO&MO&LO SIGNED.
* ASSUMES FAC .LT. 2^23 = 8388608
QINT        LDA   FACEXP
            BEQ   CLRFAC                 ; IF ZERO, GOT IT.
            SEC
            SBC   #{{$08*ADDPRC}+$98}    ; GET NUMBER OF PLACES TO SHIFT.
            BIT   FACSGN
            BPL   QISHFT
            PHA                          ; OpenII: NEGFCH uses X
            LDA   #$FF
            STA   BITS                   ; PUT 377 IN WHEN SHFTR SHIFTS BYTES.
            JSR   NEGFCH                 ; TRULY NEGATE QUANTITY IN FAC.
            PLA
QISHFT      LDX   #FAC
            CMP   #$F9
            BPL   QINT1                  ; IF NUMBER OF PLACES .GE. 7
* SHIFT 1 PLACE AT A TIME.
            JSR   SHIFTR                 ; START SHIFTING BYTES, THEN BITS.
            STY   BITS                   ; ZERO BITS SINCE ADDER WANTS ZERO.
QINTRT      RTS
QINT1       TAY                          ; PUT COUNT IN COUNTER.
            LDA   FACSGN
            AND   #$80                   ; GET SIGN BIT.
            LSR   FACHO                  ; SAVE FIRST SHIFTED BYTE.
            ORA   FACHO
            STA   FACHO
            JSR   ROLSHF                 ; SHIFT THE REST.
            STY   BITS                   ; ZERO [BITS].
            RTS
* GREATEST INTEGER FUNCTION.
INT         LDA   FACEXP
            CMP   #{{$08*ADDPRC}+$98}
            BCS   INTRTS                 ; FORGET IT.
            JSR   QINT
            STY   FACOV                  ; CLR OVERFLOW BYTE.
            LDA   FACSGN
            STY   FACSGN                 ; MAKE FAC LOOK POSITIVE.
            EOR   #$80                   ; GET COMPLEMENT OF SIGN IN CARRY.
            ROL
            LDA   #{{$08*ADDPRC}+$98}
            STA   FACEXP
            LDA   FACLO
            STA   INTEGR
            JMP   FADFLT
CLRFAC      STA   FACHO                  ; MAKE IT REALLY ZERO.
            STA   FACMOH
            STA   FACMO
            STA   FACLO
            TAY
INTRTS      RTS
*@unit

*----------------------------------------------------------------------
* FLOATING POINT INPUT ROUTINE.
*----------------------------------------------------------------------
* NUMBER INPUT IS LEFT IN FAC.
* AT ENTRY [TXTPTR] POINTS TO THE FIRST CHARACTER IN A TEXT BUFFER.
* THE FIRST CHARACTER IS ALSO IN ACCA. FIN PACKS THE DIGITS
* INTO THE FAC AS AN INTEGER AND KEEPS TRACK OF WHERE THE
* DECIMAL POINT IS. [DPTFLG] TELL WHETHER A DP HAS BEEN
* SEEN. [DECCNT] IS THE NUMBER OF DIGITS AFTER THE DP.
* AT THE END [DECCNT] AND THE EXPONENT ARE USED TO
* DETERMINE HOW MANY TIMES TO MULTIPLY OR DIVIDE BY TEN
* TO GET THE CORRECT NUMBER.
FIN         LDY   #$00                   ; ZERO FACSGN&SGNFLG.
            LDX   #{$09+ADDPRC}          ; ZERO EXP AND HO (AND MOH).
FINZLP      STY   DECCNT,X               ; ZERO MO AND LO.
            DEX                          ; ZERO TENEXP AND EXPSGN
            BPL   FINZLP                 ; ZERO DECCNT, DPTFLG.
            BCC   FINDGQ                 ; FLAGS STILL SET FROM CHRGET.
            CMP   #$2D                   ; A NEGATIVE SIGN?
            BNE   QPLUS                  ; NO, TRY PLUS SIGN.
            STX   SGNFLG                 ; IT'S NEGATIVE. (X=377).
            BEQ   FINC                   ; ALWAYS BRANCHES.
QPLUS       CMP   #$2B                   ; PLUS SIGN?
            BNE   FIN1                   ; YES, SKIP IT.
FINC        JSR   CHRGET
FINDGQ      BCC   FINDIG
FIN1        CMP   #$2E                   ; THE DP?
            BEQ   FINDP                  ; NO KIDDING.
            CMP   #$45                   ; EXPONENT FOLLOWS.
            BNE   FINE                   ; NO.
* HERE TO CHECK FOR SIGN OF EXP.
            JSR   CHRGET                 ; YES. GET ANOTHER.
            BCC   FNEDG1                 ; IT IS A DIGIT. (EASIER THAN
* BACKING UP POINTER.)
            CMP   #MINUTK                ; MINUS?
            BEQ   FINEC1                 ; NEGATE.
            CMP   #$2D                   ; MINUS SIGN?
            BEQ   FINEC1
            CMP   #PLUSTK                ; PLUS?
            BEQ   FINEC
            CMP   #$2B                   ; PLUS SIGN?
            BEQ   FINEC
            BNE   FINEC2
FINEC1      ROR   EXPSGN                 ; TURN IT ON.
FINEC       JSR   CHRGET                 ; GET ANOTHER.
FNEDG1      BCC   FINEDG                 ; IT IS A DIGIT.
FINEC2      BIT   EXPSGN
            BPL   FINE
            LDA   #$00
            SEC
            SBC   TENEXP
            BRA   FINE1
FINDP       ROR   DPTFLG
            BIT   DPTFLG
            BVC   FINC
FINE        LDA   TENEXP
FINE1       SEC
            SBC   DECCNT                 ; GET NUMBER OF PLACES TO SHIFT.
            STA   TENEXP
            BEQ   FINQNG                 ; NEGATE?
            BPL   FINMUL                 ; POSITIVE SO MULTIPLY.
FINDIV      JSR   DIV10
            INC   TENEXP                 ; DONE?
            BNE   FINDIV                 ; NO.
            BEQ   FINQNG                 ; YES.
FINMUL      JSR   MUL10
            DEC   TENEXP                 ; DONE?
            BNE   FINMUL                 ; NO
FINQNG      LDA   SGNFLG
            BMI   NEGXQS                 ; IF POSITIVE, RETURN.
            RTS
NEGXQS      JMP   NEGOP                  ; OTHERWISE, NEGATE AND RETURN.
FINDIG      PHA
            BIT   DPTFLG
            BPL   FINDG1
            INC   DECCNT
FINDG1      JSR   MUL10
            PLA                          ; GET IT BACK.
            SEC
            SBC   #$30
            JSR   FINLOG                 ; ADD IT IN.
            BRA   FINC
FINLOG      PHA
            JSR   MOVAF                  ; SAVE FAC FOR LATER.
            PLA
            JSR   FLOAT                  ; FLOAT THE VALUE IN ACCA.
            LDA   ARGSGN
            EOR   FACSGN
            STA   ARISGN                 ; RESULTANT SIGN.
            LDX   FACEXP                 ; SET SIGNS ON THING TO ADD.
            JMP   FADDT                  ; ADD TOGETHER AND RETURN.
* HERE PACK IN THE NEXT DIGIT OF THE EXPONENT.
* MULTIPLY THE OLD EXP BY 10 AND ADD IN THE NEXT
* DIGIT. NOTE: EXP OVERFLOW IS NOT CHECKED FOR.
FINEDG      LDA   TENEXP                 ; GET EXP SO FAR.
            CMP   #$0A                   ; WILL RESULT BE .GE. 100?
            BCC   MLEX10
            LDA   #$64                   ; GET 100.
            BIT   EXPSGN
            BMI   MLEXMI                 ; IF NEG EXP, NO CHK FOR OVERR.
            JMP   OVERR
MLEX10      ASL                          ; MULT BY 2 TWICE
            ASL
            CLC                          ; POSSIBLE SHIFT OUT OF HIGH.
            ADC   TENEXP                 ; LIKE MULTIPLYING BY FIVE.
            ASL                          ; AND NOW BY TEN.
            CLC
            LDY   #$00
            ADC   (TXTPTR),Y
            SEC
            SBC   #$30
MLEXMI      STA   TENEXP                 ; SAVE RESULT.
            BRA   FINEC
*@unit

*----------------------------------------------------------------------
* FLOATING POINT OUTPUT ROUTINE.
*----------------------------------------------------------------------
NZ0999      DB    $9B                    ; 99999999.9499
            DB    $3E
            DB    $BC
            DB    $1F
            DB    $FD
*@unit
NZ9999      DB    $9E                    ; 999999999.499
            DB    $6E
            DB    $6B
            DB    $27
            DB    $FD
*@unit
NZMIL       DB    $9E                    ; 10^9
            DB    $6E
            DB    $6B
            DB    $28
            DB    $00
*@unit
* OpenII: INPRT is at $ED19, LINPRT at $ED24 and its print of the FAC at
* $ED2E, each with STROUT's return: A = the last character as OUTDO returns
* it, X $00, Y = the count, C (OUTDO's) and Z set (basic.corpus.014 answer
* 1; basic.trace.003 answer 1).  FOUT follows at $ED34.
INPRT       LDA   #<INTXT
            LDY   #>INTXT
            JSR   STROUT
            LDA   {CURLIN+$01}
            LDX   CURLIN
LINPRT      STA   FACHO
            STX   {FACHO+$01}
            LDX   #$90                   ; EXPONENT OF 16.
            SEC                          ; NUMBER IS POSITIVE.
            JSR   FLOATC
PRTFAC      JSR   FOUT
            JMP   STROUT                 ; PRINT AND RETURN.
*@unit
* OpenII: FOUT ($ED34) leaves the text at $0100, sign or not, and returns
* A = $00, Y = $01, C set (basic.bas_ed34.entry.001 answers 1-3).  STR$
* enters FOUTC with Y = 0 and keeps the layout below.
FOUT        LDY   #$01
            JSR   FOUTC                  ; A: 0 at "-" ($0100), 1 at a digit
            BEQ   FOUTP                  ;   (Z from A); X as FOUTC leaves it
            LDY   #$00
:down       LDA   {FBUFFR+$01},Y         ; the text down one, with its $00
            STA   FBUFFR,Y
            BEQ   FOUTP
            INY
            BNE   :down
FOUTP       LDA   #$00
            LDY   #$01
            SEC
            RTS
*@unit
FOUTC       LDA   #$20                   ; PRINT SPACE IF POSITIVE.
            BIT   FACSGN
            BPL   FOUT1
            LDA   #$2D
FOUT1       STA   {FBUFFR-$01},Y         ; STORE THE CHARACTER.
            STA   FACSGN                 ; MAKE FAC POS FOR QINT.
            STY   FBUFPT                 ; SAVE FOR LATER.
            INY
            LDA   #$30                   ; GET ZERO TO TYPE IF FAC=0.
            LDX   FACEXP
            BEQ   FOUTZ
            JMP   JCC15
FOUTZ       JMP   FOUT19
*@unit
* OpenII: a unit of its own (see MAIN1 in basic.s).
JCC15
            LDA   #$00
            CPX   #$80                   ; IS NUMBER .LT. 1.0 ?
            BEQ   FOUT37                 ; NO.
            BCS   FOUT7
FOUT37      LDA   #<NZMIL                ; MULTIPLY BY 10^6.
            LDY   #>NZMIL
            JSR   FMULT
            LDA   #{{$0100-{$03*ADDPRC}}-$06}
FOUT7       STA   DECCNT                 ; SAVE COUNT OR ZERO IT.
FOUT4       LDA   #<NZ9999
            LDY   #>NZ9999
            JSR   FCOMP                  ; IS NUMBER .GT. 999999.499 ?
* OR 999999999.499?
            BEQ   BIGGES
            BPL   FOUT9                  ; YES. MAKE IT SMALLER.
FOUT3       LDA   #<NZ0999
            LDY   #>NZ0999
            JSR   FCOMP                  ; IS NUMBER .GT. 99999.9499 ?
* OR 99999999.9499?
            BEQ   FOUT38
            BPL   FOUT5                  ; YES. DONE MULTIPLYING.
FOUT38      JSR   MUL10                  ; MAKE IT BIGGER.
            DEC   DECCNT
            BNE   FOUT3                  ; SEE IF THAT DOES IT.
* THIS ALWAYS GOES.
FOUT9       JSR   DIV10                  ; MAKE IT SMALLER.
            INC   DECCNT
            BNE   FOUT4                  ; SEE IF THAT DOES IT.
* THIS ALWAYS GOES.
FOUT5       JSR   FADDH                  ; ADD A HALF TO ROUND UP.
BIGGES      JSR   QINT
            LDX   #$01                   ; DECIMAL POINT COUNT.
            LDA   DECCNT
            CLC
            ADC   #{{$03*ADDPRC}+$07}    ; SHOULD NUMBER BE PRINTED IN E NOTATION?
* IE, IS NUMBER .LT. .01 ?
            BMI   FOUTPI                 ; YES.
            CMP   #{{$03*ADDPRC}+$08}    ; IS IT .GT. 999999 (999999999)?
            BCS   FOUT6                  ; YES. USE E NOTATION.
            ADC   #$FF                   ; NUMBER OF PLACES BEFORE DECIMAL POINT.
            TAX                          ; PUT INTO ACCX.
            LDA   #$02                   ; NO E NOTATION.
FOUTPI      SEC
FOUT6       SBC   #$02                   ; EFFECTIVELY ADD 5 TO ORIG EXP.
            STA   TENEXP                 ; THAT IS THE EXPONENT TO PRINT.
            STX   DECCNT                 ; NUMBER OF DECIMAL PLACES.
            TXA
            BEQ   FOUT39
            BPL   FOUT8                  ; SOME PLACES BEFORE DEC PNT.
FOUT39      LDY   FBUFPT                 ; GET POINTER TO OUTPUT.
            LDA   #$2E                   ; PUT IN "."
            INY
            STA   {FBUFFR-$01},Y
            TXA
            BEQ   FOUT16
            LDA   #$30                   ; GET THE ENSUING ZERO.
            INY
            STA   {FBUFFR-$01},Y
FOUT16      STY   FBUFPT                 ; SAVE FOR LATER.
FOUT8       LDY   #$00
FOUTIM      LDX   #$80                   ; FIRST PASS THRU, ACCX HAS MSB SET.
FOUT2       LDA   FACLO
            CLC
            ADC   {{FOUTBL+$02}+ADDPRC},Y
            STA   FACLO
            LDA   FACMO
            ADC   {{FOUTBL+$01}+ADDPRC},Y
            STA   FACMO
            LDA   FACMOH
            ADC   {FOUTBL+$01},Y
            STA   FACMOH
            LDA   FACHO
            ADC   FOUTBL,Y
            STA   FACHO
            INX                          ; IT WAS DONE YET ANOTHER TIME.
            BCS   FOUT41
            BPL   FOUT2
            BMI   FOUT40
FOUT41      BMI   FOUT2
FOUT40      TXA
            BCC   FOUTYP                 ; CAN USE ACCA AS IS.
            EOR   #$FF                   ; FIND 11.-[A].
            ADC   #$0A                   ; C IS STILL ON TO COMPLETE NEGATION.
* AND WILL ALWAYS BE ON AFTER.
FOUTYP      ADC   #$2F                   ; GET A CHARACTER TO PRINT.
            INY                          ; BUMP POINTER UP.
            INY
            INY
            INY
            STY   FDECPT
            LDY   FBUFPT
            INY                          ; POINT TO PLACE TO STORE OUTPUT.
            TAX
            AND   #$7F                   ; GET RID OF MSB.
            STA   {FBUFFR-$01},Y
            DEC   DECCNT
            BNE   STXBUF                 ; NOT TIME FOR DP YET.
            LDA   #$2E
            INY
            STA   {FBUFFR-$01},Y         ; STORE DP.
STXBUF      STY   FBUFPT                 ; STORE PNTR FOR LATER.
            LDY   FDECPT
FOUTCM      TXA                          ; COMPLEMENT ACCX
            EOR   #$FF                   ; COMPLEMENT ACCA.
            AND   #$80                   ; SAVE ONLY MSB.
            TAX
            CPY   #{FDCEND-FOUTBL}
            BNE   FOUT2                  ; CONTINUE WITH OUTPUT.
FOULDY      LDY   FBUFPT                 ; GET BACK OUTPUT PNTR.
FOUT11      LDA   {FBUFFR-$01},Y         ; REMOVE TRAILING ZEROES.
            DEY
            CMP   #$30
            BEQ   FOUT11
            CMP   #$2E
            BEQ   FOUT12                 ; RUN INTO DP. STOP.
            INY                          ; SOMETHING ELSE. SAVE IT.
FOUT12      LDA   #$2B
            LDX   TENEXP
            BEQ   FOUT17                 ; NO EXPONENT TO OUTPUT.
            BPL   FOUT14
            LDA   #$00
            SEC
            SBC   TENEXP
            TAX
            LDA   #$2D                   ; EXPONENT IS NEGATIVE.
FOUT14      STA   {{FBUFFR-$01}+$02},Y   ; STORE SIGN OF EXP
            LDA   #$45
            STA   {{FBUFFR-$01}+$01},Y   ; STORE THE "E" CHARACTER.
            TXA
            LDX   #$2F
            SEC
FOUT15      INX                          ; MOVE CLOSER TO OUTPUT VALUE.
            SBC   #$0A                   ; SUBTRACT 10.
            BCS   FOUT15                 ; NOT NEGATIVE YET.
            ADC   #$3A                   ; GET SECOND OUTPUT CHARACTER.
            STA   {{FBUFFR-$01}+$04},Y   ; STORE HIGH DIGIT.
            TXA
            STA   {{FBUFFR-$01}+$03},Y   ; STORE	LOW DIGIT.
            LDA   #$00                   ; PUT IN TERMINATOR.
            STA   {{FBUFFR-$01}+$05},Y
            BEQ   FOUT20                 ; RETURN. (ALWAYS BRANCHES).
FOUT19      STA   {FBUFFR-$01},Y         ; STORE THE CHARACTER.
FOUT17      LDA   #$00                   ; A TERMINATOR.
            STA   {{FBUFFR-$01}+$01},Y
* OpenII: a positive number has no sign position (AS p.2: PRINT 1;2;3
* gives 123).  [Y,A] points at the "-" or at the first digit.
FOUT20      LDY   #$01
            LDA   FBUFFR
            CMP   #$2D
            BEQ   FOUTNG
            TYA
            RTS
FOUTNG      LDA   #$00
FPWRRT      RTS                          ; ALL DONE.
*@unit
FHALF       DB    $80                    ; 1/2
            DB    $00
ZERO        DB    $00
            DB    $00
            DB    $00
* POWER OF TEN TABLE
FOUTBL      DB    $FA                    ; -100,000,000
            DB    $0A
            DB    $1F
            DB    $00
            DB    $00                    ; 10,000,000
            DB    $98
            DB    $96
            DB    $80
            DB    $FF                    ; -1,000,000
            DB    $F0
            DB    $BD
            DB    $C0
            DB    $00                    ; 100,000
            DB    $01
            DB    $86
            DB    $A0
            DB    $FF                    ; -10,000
            DB    $FF
            DB    $D8
            DB    $F0
            DB    $00                    ; 1000
            DB    $00
            DB    $03
            DB    $E8
            DB    $FF                    ; -100
            DB    $FF
            DB    $FF
            DB    $9C
            DB    $00                    ; 10
            DB    $00
            DB    $00
            DB    $0A
            DB    $FF                    ; -1
            DB    $FF
            DB    $FF
            DB    $FF
FDCEND

*----------------------------------------------------------------------
* EXPONENTIATION AND SQUARE ROOT FUNCTION.
*----------------------------------------------------------------------
* SQUARE ROOT FUNCTION --- SQR(A)
* USE SQR(X)=X^.5
SQR         JSR   MOVAF                  ; MOVE FAC INTO ARG.
            LDA   #<FHALF
            LDY   #>FHALF
            JSR   MOVFM                  ; PUT MEMORY INTO FAC.
* LAST THING FETCHED IS FACEXP. INTO ACCX.
* JMP	FPWRT		;FALL INTO FPWRT.
* EXPONENTIATION ---  X^Y.
* N.B.  0^0=1
* FIRST CHECK IF Y=0. IF SO, THE RESULT IS 1.
* NEXT CHECK IF X=0. IF SO THE RESULT IS 0.
* THEN CHECK IF X.GT.0. IF NOT CHECK THAT Y IS AN INTEGER.
* IF SO, NEGATE X, SO THAT LOG DOESN'T GIVE FCERR.
* IF X IS NEGATIVE AND Y IS ODD, NEGATE THE RESULT
* RETURNED BY EXP.
* TO COMPUTE THE RESULT USE X^Y=EXP((Y*LOG(X)).
FPWRT       BEQ   EXP                    ; IF FAC=0, JUST EXPONENTIATE THAT.
            LDA   ARGEXP                 ; IS X=0?
            BNE   FPWRT1
            JMP   ZEROF1                 ; ZERO FAC.
FPWRT1      LDX   #<TEMPF3               ; SAVE FOR LATER IN A TEMP.
            LDY   #>TEMPF3
            JSR   MOVMF
* Y=0 ALREADY. GOOD IN CASE NO ONE CALLS INT.
            LDA   ARGSGN
            BPL   FPWR1                  ; NO PROBLEMS IF X.GT.0.
            JSR   INT                    ; INTEGERIZE THE FAC.
            LDA   #<TEMPF3               ; GET ADDR OF COMPERAND.
            LDY   #>TEMPF3
            JSR   FCOMP                  ; EQUAL?
            BNE   FPWR1                  ; LEAVE X NEG. LOG WILL BLOW HIM OUT.
* A=-1 AND Y IS IRRELEVANT.
            TYA                          ; NEGATE X. MAKE POSITIVE.
            LDY   INTEGR                 ; GET EVENNESS.
FPWR1       JSR   MOVFA1                 ; ALTERNATE ENTRY POINT.
            PHY                    ; SAVE EVENNESS FOR LATER.
            JSR   LOG                    ; FIND LOG.
            LDA   #<TEMPF3               ; MULTIPLY FAC TIMES LOG(X).
            LDY   #>TEMPF3
            JSR   FMULT
            JSR   EXP                    ; EXPONENTIATE THE FAC.
            PLA
            LSR                          ; IS IT EVEN?
            BCC   NEGRTS                 ; YES. OR X.GT.0.
* NEGATE THE NUMBER IN FAC.
NEGOP       LDA   FACEXP
            BEQ   NEGRTS
            LDA   FACSGN
            EOR   #$FF
            STA   FACSGN
NEGRTS      RTS

*----------------------------------------------------------------------
* EXPONENTIATION FUNCTION.
*----------------------------------------------------------------------
* FIRST SAVE THE ORIGINAL ARGUMENT AND MULTIPLY THE FAC BY
* LOG2(E). THE RESULT IS USED TO DETERMINE IF OVERFLOW
* WILL OCCUR SINCE EXP(X)=2^(X*LOG2(E)) WHERE
* LOG2(E)=LOG(E) BASE 2. THEN SAVE THE INTEGER PART OF
* THIS TO SCALE THE ANSWER AT THE END. SINCE
* 2^Y=2^INT(Y)*2^(Y-INT(Y)) AND 2^INT(Y) IS EASY TO COMPUTE.
* NOW COMPUTE 2^(X*LOG2(E)-INT(X*LOG2(E)) BY
* P(LN(2)*(INT(X*LOG2(E))+1)-X) WHERE P IS AN APPROXIMATION
* POLYNOMIAL. THE RESULT IS THEN SCALED BY THE POWER OF 2
* PREVIOUSLY SAVED.
LOGEB2      DB    $81                    ; LOG(E) BASE 2.
            DB    $38
            DB    $AA
            DB    $3B
            DB    $29
EXPCON      DB    $07                    ; DEGREE-1
            DB    $71                    ; .000021498763697
            DB    $34
            DB    $58
            DB    $3E
            DB    $56
            DB    $74                    ; .00014352314036
            DB    $16
            DB    $7E
            DB    $B3
            DB    $1B
            DB    $77                    ; .0013422634824
            DB    $2F
            DB    $EE
            DB    $E3
            DB    $85
            DB    $7A                    ; .0096140170119
            DB    $1D
            DB    $84
            DB    $1C
            DB    $2A
            DB    $7C                    ; .055505126860
            DB    $63
            DB    $59
            DB    $58
            DB    $0A
            DB    $7E                    ; .24022638462
            DB    $75
            DB    $FD
            DB    $E7
            DB    $C6
            DB    $80                    ; .69314718608
            DB    $31
            DB    $72
            DB    $18
            DB    $10
            DB    $81                    ; 1.0
            DB    $00
            DB    $00
            DB    $00
            DB    $00
EXP
            LDA   #<LOGEB2               ; MULTIPLY BY LOG(E) BASE 2.
            LDY   #>LOGEB2
            JSR   FMULT
            LDA   FACOV
            ADC   #$50
            BCC   STOLD
            JSR   INCRND
STOLD       STA   OLDOV
            JSR   MOVEF                  ; TO SAVE IN ARG WITHOUT ROUND.
            LDA   FACEXP
            CMP   #$88                   ; IF ABS(FAC) .GE. 128, TOO BIG.
            BCC   EXP1
GOMLDV      JSR   MLDVEX                 ; OVERFLOW OR OVERFLOW.
EXP1        JSR   INT
            LDA   INTEGR                 ; GET LOW PART.
            CLC
            ADC   #$81
            BEQ   GOMLDV                 ; OVERFLOW OR OVERFLOW !!
            DEC                          ; SUBTRACT 1.  (OpenII: DEC; FSUBT takes no carry)
            PHA                          ; SAVE A WHILE.
            LDX   #{$04+ADDPRC}          ; PREP TO SWAP FAC AND ARG.
SWAPLP      LDA   ARGEXP,X
            LDY   FACEXP,X
            STA   FACEXP,X
            STY   ARGEXP,X
            DEX
            BPL   SWAPLP
            LDA   OLDOV
            STA   FACOV
            JSR   FSUBT
            JSR   NEGOP                  ; NEGATE FAC.
            LDA   #<EXPCON
            LDY   #>EXPCON
            JSR   POLY
            STZ   ARISGN
            PLA                          ; GET SCALE FACTOR.
            JSR   MLDEXP                 ; MODIFY FACEXP AND CHECK FOR OVERFLOW.
            RTS                          ; HAS TO DO JSR DUE TO PULAS IN MULDIV.
*@unit

*----------------------------------------------------------------------
* POLYNOMIAL EVALUATOR AND THE RANDOM NUMBER GENERATOR.
*----------------------------------------------------------------------
* EVALUATE P(X^2)*X
* POINTER TO DEGREE IS IN [Y,A].
* THE CONSTANTS FOLLOW THE DEGREE.
* FOR X=FAC, COMPUTE:
* C0*X+C1*X^3+C2*X^5+C3*X^7+...+C(N)*X^(2*N+1)
POLYX       STA   POLYPT                 ; RETAIN POLYNOMIAL POINTER FOR LATER.
            STY   {POLYPT+$01}
            JSR   MOV1F                  ; SAVE FAC IN FACTMP.
            LDA   #TEMPF1
            JSR   FMULT                  ; COMPUTE X^2.
            JSR   POLY1                  ; COMPUTE P(X^2).
            LDA   #<TEMPF1
            LDY   #>TEMPF1
            JMP   FMULT                  ; MULTIPLY BY FAC AGAIN.
*@unit
* POLYNOMIAL EVALUATOR.
* POINTER TO DEGREE IS IN [Y,A].
* COMPUTE:
* C0+C1*X+C2*X^2+C3*X^3+C4*X^4+...+C(N-1)*X^(N-1)+C(N)*X^N.
POLY        STA   POLYPT
            STY   {POLYPT+$01}
POLY1       JSR   MOV2F                  ; SAVE FAC.
            LDA   (POLYPT),Y
            STA   DEGREE
            LDY   POLYPT
            INY
            TYA
            BNE   POLY3
            INC   {POLYPT+$01}
POLY3       STA   POLYPT
            LDY   {POLYPT+$01}
POLY2       JSR   FMULT
            LDA   POLYPT                 ; GET CURRENT POINTER.
            LDY   {POLYPT+$01}
            CLC
            ADC   #{$04+ADDPRC}
            BCC   POLY4
            INY
POLY4       STA   POLYPT
            STY   {POLYPT+$01}
            JSR   FADD                   ; ADD IN CONSTANT.
            LDA   #<TEMPF2               ; MULTIPLY THE ORIGINAL FAC.
            LDY   #>TEMPF2
            DEC   DEGREE                 ; DONE?
            BNE   POLY2
RANDRT      RTS                          ; YES.
* PSUEDO-RANDOM NUMBER GENERATOR.
* IF ARG=0, THE LAST RANDOM NUMBER GENERATED IS RETURNED.
* IF ARG .LT. 0, A NEW SEQUENCE OF RANDOM NUMBERS IS
* STARTED USING THE ARGUMENT.
* TO FORM THE NEXT RANDOM NUMBER IN THE SEQUENCE,
* MULTIPLY THE PREVIOUS RANDOM NUMBER BY A RANDOM CONSTANT
* AND ADD IN ANOTHER RANDOM CONSTANT. THE THEN HO
* AND LO BYTES ARE SWITCHED, THE EXPONENT IS PUT WHERE
* IT WILL BE SHIFTED IN BY NORMAL, AND THE EXPONENT IN THE FAC
* IS SET TO 200 SO THE RESULT WILL BE LESS THAN 1. THIS
* IS THEN NORMALIZED AND SAVED FOR THE NEXT TIME.
* THE HO AND LOW BYTES WERE SWITCHED SO THERE WILL BE A
* RANDOM CHANCE OF GETTING A NUMBER LESS THAN OR GREATER
* THAN .5 .
RMULZC      DB    $98
            DB    $35
            DB    $44
            DB    $7A
RADDZC      DB    $68
            DB    $28
            DB    $B1
            DB    $46
RND         JSR   SIGN                   ; GET SIGN INTO ACCX.
            TAX                          ; GET INTO ACCX, SINCE "MOVFM" USES ACCX.
            BMI   RND1                   ; START NEW SEQUENCE IF NEGATIVE.
QSETNR      LDA   #<RNDX                 ; GET LAST ONE INTO FAC.
            LDY   #>RNDX
            JSR   MOVFM
            TXA                          ; FAC WAS ZERO?
            BEQ   RANDRT                 ; RESTORE LAST ONE.
            LDA   #<RMULZC               ; MULTIPLY BY RANDOM CONSTANT.
            LDY   #>RMULZC
            JSR   FMULT
            LDA   #<RADDZC
            LDY   #>RADDZC
            JSR   FADD                   ; ADD RANDOM CONSTANT.
RND1        LDX   FACLO
            LDA   FACHO
            STA   FACLO
            STX   FACHO                  ; REVERSE HO AND LO.
STRNEX      STZ   FACSGN
            LDA   FACEXP                 ; PUT EXP WHERE IT WILL
            STA   FACOV                  ; BE SHIFTED IN BY NORMAL.
            LDA   #$80
            STA   FACEXP                 ; MAKE RESULT BETWEEN 0 AND 1.
            JSR   NORMAL                 ; NORMALIZE.
            LDX   #<RNDX
            LDY   #>RNDX
GMOVMF      JMP   MOVMF                  ; PUT NEW ONE INTO MEMORY.
*@unit

*----------------------------------------------------------------------
* SINE, COSINE AND TANGENT FUNCTIONS.
*----------------------------------------------------------------------
* COSINE FUNCTION.
* USE COS(X)=SIN(X+PI/2)
COS         LDA   #<PI2                  ; PNTR TO PI/2.
            LDY   #>PI2
            JSR   FADD                   ; ADD IT IN.
* FALL INTO SIN.
* SINE FUNCTION.
* USE IDENTITIES TO GET FAC IN QUADRANTS I OR IV.
* THE FAC IS DIVIDED BY 2*PI AND THE INTEGER PART IS IGNORED
* BECAUSE SIN(X+2*PI)=SIN(X). THEN THE ARGUMENT CAN BE COMPARED
* WITH PI/2 BY COMPARING THE RESULT OF THE DIVISION
* WITH PI/2/(2*PI)=1/4.
* IDENTITIES ARE THEN USED TO GET THE RESULT IN QUADRANTS
* I OR IV. AN APPROXIMATION POLYNOMIAL IS THEN USED TO
* COMPUTE SIN(X).
SIN         JSR   MOVAF
            LDA   #<TWOPI                ; GET PNTR TO DIVISOR.
            LDY   #>TWOPI
            LDX   ARGSGN                 ; GET SIGN OF RESULT.
            JSR   FDIVF
            JSR   MOVAF                  ; GET RESULT INTO ARG.
            JSR   INT                    ; INTEGERIZE FAC.
            STZ   ARISGN
            JSR   FSUBT                  ; KEEP ONLY THE FRACTIONAL PART.
            LDA   #<FR4                  ; GET PNTR TO 1/4.
            LDY   #>FR4
            JSR   FSUB                   ; COMPUTE 1/4-FAC.
            LDA   FACSGN                 ; SAVE SIGN FOR LATER.
            PHA
            BPL   SIN1                   ; FIRST QUADRANT.
            JSR   FADDH                  ; ADD 1/2 TO FAC.
            LDA   FACSGN                 ; SIGN IS NEGATIVE?
            BMI   SIN2
            LDA   TANSGN                 ; QUADRANTS II AND III COME HERE.
            EOR   #$FF
            STA   TANSGN
SIN1        JSR   NEGOP                  ; IF POSITIVE, NEGATE IT.
SIN2        LDA   #<FR4                  ; POINTER TO 1/4.
            LDY   #>FR4
            JSR   FADD                   ; ADD IT IN.
            PLA                          ; GET ORIGINAL QUADRANT.
            BPL   SIN3
            JSR   NEGOP                  ; IF NEGATIVE, NEGATE RESULT.
SIN3        LDA   #<SINCON
            LDY   #>SINCON
GPOLYX      JMP   POLYX                  ; DO APPROXIMATION POLYNOMIAL.
*@unit
* TANGENT FUNCTION.
TAN         JSR   MOV1F                  ; MOVE FAC INTO TEMPORARY.
            STZ   TANSGN
            JSR   SIN                    ; COMPUTE THE SIN.
            LDX   #<TEMPF3
            LDY   #>TEMPF3
            JSR   GMOVMF                 ; PUT SIGN INTO OTHER TEMP.
            LDA   #<TEMPF1
            LDY   #>TEMPF1
            JSR   MOVFM                  ; PUT THIS MEMORY LOC INTO FAC.
            STZ   FACSGN
            LDA   TANSGN
            JSR   COSC                   ; COMPUTE COSINE.
            LDA   #<TEMPF3               ; ADDRESS OF SINE VALUE.
            LDY   #>TEMPF3
GFDIV       JMP   FDIV                   ; DIVIDE SINE BY COSINE AND RETURN.
*@unit
COSC        PHA
            JMP   SIN1
*@unit
PI2         DB    $81                    ; PI/2
            DB    $49
            DB    $0F
            DB    {$DB-ADDPRC}
            DB    $A2
*@unit
FR4         DB    $7F                    ; 1/4
            DB    $00
            DB    $00
            DB    $00
            DB    $00
*@unit
SINCON      DB    $05                    ; DEGREE-1.
            DB    $84                    ; -14.381383816
            DB    $E6
            DB    $1A
            DB    $2D
            DB    $1B
            DB    $86                    ; 42.07777095
            DB    $28
            DB    $07
            DB    $FB
            DB    $F8
            DB    $87                    ; -76.704133676
            DB    $99
            DB    $68
            DB    $89
            DB    $01
            DB    $87                    ; 81.605223690
            DB    $23
            DB    $35
            DB    $DF
            DB    $E1
            DB    $86                    ; -41.34170209
            DB    $A5
            DB    $5D
            DB    $E7
            DB    $28
TWOPI       DB    $83                    ; OpenII: share SIN polynomial coefficient 2*PI
            DB    $49
            DB    $0F
            DB    $DA
            DB    $A2
            DB    $A1                    ; 7.2362932E7
            DB    $54
            DB    $46
            DB    $8F
            DB    $13
            DB    $8F                    ; 73276.2515
            DB    $52
            DB    $43
            DB    $89
            DB    $CD

*----------------------------------------------------------------------
* ARCTANGENT FUNCTION.
*----------------------------------------------------------------------
* USE IDENTITIES TO GET ARG BETWEEN 0 AND 1 AND THEN USE AN
* APPROXIMATION POLYNOMIAL TO COMPUTE ARCTAN(X).
ATN         LDA   FACSGN                 ; WHAT IS SIGN?
            PHA                          ; (MEANWHILE SAVE FOR LATER.)
            BPL   ATN1
            JSR   NEGOP                  ; IF NEGATIVE, NEGATE FAC.
* USE ARCTAN(X)=-ARCTAN(-X) .
ATN1        LDA   FACEXP
            PHA                          ; SAVE THIS TOO FOR LATER.
            CMP   #$81                   ; SEE IF FAC .GE. 1.0 .
            BCC   ATN2                   ; IT IS LESS THAN 1.
            LDA   #<FONE                 ; GET PNTR TO 1.0 .
            LDY   #>FONE
            JSR   FDIV                   ; COMPUTE RECIPROCAL.
* USE ARCTAN(X)=PI/2-ARCTAN(1/X) .
ATN2        LDA   #<ATNCON               ; PNTR TO ARCTAN CONSTANTS.
            LDY   #>ATNCON
            JSR   POLYX
            PLA
            CMP   #$81                   ; WAS ORIGINAL ARGUMENT .LT. 1 ?
            BCC   ATN3                   ; YES.
            LDA   #<PI2
            LDY   #>PI2
            JSR   FSUB                   ; SUBTRACT ARCTAGN FROM PI/2.
ATN3        PLA                          ; WAS ORIGINAL ARGUMENT POSITIVE?
            BPL   ATN4                   ; YES.
            JMP   NEGOP                  ; IF NEGATIVE, NEGATE RESULT.
ATN4        RTS                          ; ALL DONE.
*@unit
ATNCON      DB    $0B                    ; DEGREE-1.
            DB    $76                    ; -.0006847939119
            DB    $B3
            DB    $83
            DB    $BD
            DB    $D3
            DB    $79                    ; .004850942156
            DB    $1E
            DB    $F4
            DB    $A6
            DB    $F5
            DB    $7B                    ; -.01611170184
            DB    $83
            DB    $FC
            DB    $B0
            DB    $10
            DB    $7C                    ; .03420963805
            DB    $0C
            DB    $1F
            DB    $67
            DB    $CA
            DB    $7C                    ; -.05427913276
            DB    $DE
            DB    $53
            DB    $CB
            DB    $C1
            DB    $7D                    ; .07245719654
            DB    $14
            DB    $64
            DB    $70
            DB    $4C
            DB    $7D                    ; -.08980239538
            DB    $B7
            DB    $EA
            DB    $51
            DB    $7A
            DB    $7D                    ; .1109324134
            DB    $63
            DB    $30
            DB    $88
            DB    $7E
            DB    $7E                    ; -.1428398077
            DB    $92
            DB    $44
            DB    $99
            DB    $3A
            DB    $7E                    ; .1999991205
            DB    $4C
            DB    $CC
            DB    $91
            DB    $C7
            DB    $7F                    ; -.3333333157
            DB    $AA
            DB    $AA
            DB    $AA
            DB    $13
            DB    $81                    ; 1.0
            DB    $00
            DB    $00
            DB    $00
            DB    $00

*----------------------------------------------------------------------
* SYSTEM INITIALIZATION CODE.
*----------------------------------------------------------------------
* THIS INITIALIZES THE BASIC INTERPRETER FOR THE M6502 AND SHOULD BE
* LOCATED WHERE IT WILL BE WIPED OUT IN RAM IF CODE IS ALL IN RAM.
* SO ZEROING AT TXTTAB DOESN'T PREVENT
* RESTARTING INIT
INITAT      INC   {CHRGET+$07}           ; INCREMENT THE WHOLE TXTPTR.
            BNE   CHZGOT
            INC   {CHRGET+$08}
CHZGOT      LDA   {CHZSP+$01}            ; A LOAD WITH AN EXT ADDR.
* OpenII: CHZCMP is on $F114, where corpus titles' rewritten CHRGET ends
* (basic.corpus.009 answer 1).  The load above names the $20 below, so
* that, entered there with a space, this ROM copy runs TXTPTR on as the
* reference's does.  In RAM BASIC sets TXTPTR before any use.
CHZCMP      CMP   #$3A                   ; IS IT A ":"?
            BCS   CHZRTS                 ; IT IS .GE. ":"
CHZSP       CMP   #$20                   ; SKIP SPACES.
            BEQ   INITAT
            SEC
            SBC   #$30                   ; ALL CHARS .GT. "9" HAVE RET'D SO
            SEC
            SBC   #$D0                   ; SEE IF NUMERIC.
* TURN CARRY ON IF NUMERIC.
* ALSO, SETZ IF NULL.
CHZRTS      RTS                          ; RETURN TO CALLER.
            DB    $80                    ; LOADED OR FROM ROM.
            DB    $4F                    ; THE INITIAL RANDOM NUMBER.
            DB    $C7
            DB    $52
            DB    $58
* OpenII: INIT, its memory-size and width dialogue and its messages are
* replaced by COLDST in apple.s, which copies CHRGET from INITAT above.

*@unit
* ZFAC0 ($F000, placed on its entry; in hclr.s, pack 0, until $FB51 needed
* the room): not an interface on the reference (basic.corpus.014
* answer 1: the middle of a longer calculation, depending on much of zero
* page).  This is its zero result, which open.differences.001 answer 4
* measured for FAC - ARG from -1 to 0.999 (and Blitzkrieg's one call,
* basic.corpus.016 answer 2): the FAC zero (exponent $00), $A2-$A4 and $AC
* $00, ARG $00 $80 $00 $00 $00 $00, A, X and Y $00, Z set, N, V and C clear.
* $A3-$A4 are the reference's working space and $AB a value of its
* constants (withheld); they are left $00 here.  The FAC's mantissa holds
* one of the reference's constants (withheld) and is left as it was; its
* non-zero results are withheld too.
ZFAC0       LDX   #$F5              ; $A2-$AC, X ending $00
:zero       STZ   {FACOV+$01},X
            INX
            BNE   :zero
            STZ   FAC
            LDA   #$80
            STA   ARGHO
            TXA
            TAY
            CLC
            CLV
            RTS
