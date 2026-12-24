"""Corrections to the decompile, by function: exact text replacements. A text that is not found is an error."""
import re

# globals that hold pointers or that Ghidra typed too generally
TYPES = {
    0x1405b0440: 'int32_t*',   # config: the column widths of the language
    0x14080cfe8: 'uint8_t*',   # the name in the text being laid out
    0x141badf90: 'Code*',
    0x1417add90: 'uint64_t',   # mouse buttons that went down (bytes are tested too)
    0x1417adda8: 'uint64_t',
}
RETURNS = {0x14000d0d0: 'undefined8', 0x140029080: 'ulonglong', 0x1400294f0: 'undefined8',
           0x14002a3a0: 'undefined8'}  # (junk) results the callers copy

# Why each of them, checked against the disassembly:
# - (int)ScrWork, FUN_x(ScrWork[..]): what is left in a register at the call; the called function has no such parameter
# - casts of the right side to the type of the global: the value is the same address
# - 0x14000c3f0: the result of 0x140022b00 is not used (call at 0x14000c66b)
# - 0x140005f40: ID3D11DeviceContext slot 0x158 / 8 = 43, RSSetState: the engine draws without culling
# - 0x14000af80: rsi = 0x140531fc0 (0x14000afe7) is stepped by 4 bytes
# - 0x1400443b0: one 16 byte store
FIXES = {
    0x14002e710: [('(int)ScrWork', '0'), ('FUN_14002b1a0(ScrWork[0x865])', 'FUN_14002b1a0()'),
                  ('FUN_14000f6c0(ScrWork[0x865])', 'FUN_14000f6c0()')],
    0x140029080: [('DAT_1405afa20 = &', 'DAT_1405afa20 = (ulonglong)&'),
                  ('_DAT_1405b0988 = local', '_DAT_1405b0988 = (ulonglong)local'),
                  ('_DAT_1405b09e8 = local', '_DAT_1405b09e8 = (ulonglong)local')],
    0x140034320: [('DAT_1405b0440 = &', 'DAT_1405b0440 = (int *)&')],
    0x14005a050: [('DAT_1405b0440 = &', 'DAT_1405b0440 = (int *)&')],
    0x140050770: [('(&DAT_1417ac320)[lVar7] = puVar6', '(&DAT_1417ac320)[lVar7] = (ulonglong)puVar6')],
    0x140047390: [('DAT_14080cfe8 == (char *)0x0', 'DAT_14080cfe8 == 0')],
    0x14001c4b0: [('fVar11 = 1.14906e-43;', 'fVar11 = 0x52;')],  # surface 82, mov ecx, 0x52 at 0x14001d451
    0x14000c3f0: [('uVar6 = FUN_140022b00(', 'FUN_140022b00(')],
    0x140005f40: [('(**(code **)(**(longlong **)(&DAT_1402504a8 + (longlong)DAT_140232578 * 8) + 0x158))', '(void)sizeof')],
    0x14000af80: [('(&DAT_140531fc0 + (uVar2 - 1) <', '((int *)&DAT_140531fc0 + (uVar2 - 1) <'),
                  ('< &DAT_140531fc0)', '< (int *)&DAT_140531fc0)')],
    0x140031fb0: [('(int)ScrWork', '0')],
    0x1400443b0: [('*(undefined1 (*) [16])(lVar9 + 0x18 + uVar8 * 0x48) = auVar3;',
                   'memcpy((void *)(lVar9 + 0x18 + uVar8 * 0x48),auVar3,16);')],
}

# What LanguageBarrier changes in the running program (src/games/noah/patchtext.cpp): replaced functions, by the code
# before their first line, and corrections inside of functions. Patched() is false without the Chinese patch.
REPLACED = {
    0x140045830: 'if (Patched()) return PatchDrawText(param_2,param_3,param_4,param_5,param_7,param_8,param_9);',
    0x140045630: 'if (Patched()) return PatchDrawText(param_2,param_3,0,param_4,(int)param_6,0x15,param_8);',
    0x140045c30: 'if (Patched()) { PatchDrawParagraph(param_2,param_3,param_4,param_5,param_7,param_8,param_9,param_10); return 0; }',
    0x1400460d0: 'if (Patched()) return PatchLineCount(param_1,param_2,param_3);',
    0x140046320: 'if (Patched()) return PatchTextWidth(param_1,param_2,param_3);',
    0x14003f2a0: 'if (Patched()) { PatchDrawMessage(param_1,param_2,param_3,param_4,param_5); return; }',
    0x14003ef60: 'if (Patched()) { PatchDrawMessage(param_1,param_2,param_3,0,0); return; }',
    0x140040f70: 'if (Patched() && param_3 == 4) { PatchLayoutTip(param_1); return 1; }',
    0x140046ad0: 'if (Patched()) { PatchDrawTip(param_4,param_10); return; }',
}
PATCHED = {
    # the width of every glyph of a message comes from the font (dialogueLayoutWidthLookup1..3)
    0x140040f70: [('              uVar8 = 0x11;\n            }\n          }\n          (&DAT_14066b350)[uVar16] = 0;',
                   '              uVar8 = 0x11;\n            }\n          }\n          uVar8 = PatchWidth(uVar22,uVar8);\n'
                   '          (&DAT_14066b350)[uVar16] = 0;'),
                  ('            bVar10 = (&DAT_1401da350)[uVar9];\n          }\n',
                   '            bVar10 = (&DAT_1401da350)[uVar9];\n          }\n          bVar10 = PatchWidth((uint)uVar9,bVar10);\n'),
                  ('            bVar10 = 0x20;\n          }\n          uVar22 = (int)uVar18 * 4;',
                   '            bVar10 = 0x20;\n          }\n          bVar10 = PatchWidth(uVar8,bVar10);\n'
                   '          uVar22 = (int)uVar18 * 4;')],
    # VerticalCharacterOffset: 0x14003fd1e jae -> jmp
    0x14003f630: [('if (uVar11 < 0x180) {', 'if (uVar11 < 0x180 && !Patched()) {')],
    # SkipCHNFix: the jump at 0x14004e63a goes to 0x14004eafe, which marks the line as read
    0x14004e040: [('''          pbVar10[0xa0] = (pbVar10[0xa0] | 0x40) ^ 0x40;
''', '''          pbVar10[0xa0] = (pbVar10[0xa0] | 0x40) ^ 0x40;
          if (Patched()) FUN_140045550(ScrWork[uVar16 * 2 + 0x92a],ScrWork[uVar16 * 2 + 0x929]);
''')],
    # ShortcutHoverFix: no sound for the entry under the pointer (call at 0x140033954)
    0x1400337a0: [('''      FUN_140075fd0(0x141dc3df0,&DAT_141c21f10,1);
      if ((DAT_1417add90 & 1) != 0) {''', '''      if (!Patched()) FUN_140075fd0(0x141dc3df0,&DAT_141c21f10,1);
      if ((DAT_1417add90 & 1) != 0) {''')],
    # BGMVolumeReductionFlag: voices do not lower the music, 0x1400273c8 je -> jmp
    0x140027180: [('if (_DAT_1417ac1c0 == 0) goto LAB_14002740e;', 'if (_DAT_1417ac1c0 == 0 || Patched()) goto LAB_14002740e;')],
    # setTipHeight, setTipHeight2
    0x14002a3a0: [('DAT_1405a710c = DAT_14080c3f4 + 10;', 'DAT_1405a710c = PatchTipHeight(DAT_14080c3f4) + 10;')],
    0x1400294f0: [('DAT_1405a710c = DAT_14080c3f4 + 10;', 'DAT_1405a710c = PatchTipHeight(DAT_14080c3f4) + 10;')],
    # FixBlueSkyKeyboard2
    0x14005bbe0: [('FUN_140032880();', 'PatchTitleInput();')],
}


def apply(address, text):
    for old, new in PATCHED.get(address, []):
        if old not in text:
            raise SystemExit('%x: place of a patch not found: %r' % (address, old))
        text = text.replace(old, new)
    if address in REPLACED:
        text = text.replace('\n{\n', '\n{\n  ' + REPLACED[address] + '\n', 1)
    for old, new in FIXES.get(address, []):
        if old not in text:
            raise SystemExit('%x: fix not found: %r' % (address, old))
        text = text.replace(old, new)
    if address == 0x14003db10:  # the loudspeaker of a line: a masked sprite through the renderer object
        text, n = re.subn(r'(\((\w+) < 0x286\)\) &&\n(?:(?!0x286).)*?0xffffff,(\w+)\);.*?)FUN_140069890\(&DAT_141dd97b0,&local_c8,0,2\);'
                          r'(.*?while \((\w+) <)', r'\1BacklogVoiceIcon(\2,\5,\3);\4', text, flags=re.S)
        if n != 1:
            raise SystemExit('voice icon not found')
    # text table 0 (01:21), a pointer that is mostly used as an integer
    text = re.sub(r'\bDAT_1417ac320\[1\]', '((int *)DAT_1417ac320)[1]', text)
    text = re.sub(r'(?<=,)\*DAT_1417ac320\b', '*(int *)DAT_1417ac320', text)
    # the expression in a text (a colour tag) is evaluated on a thread structure on the stack, of which Ghidra made a
    # buffer and the variable at +0x158, the instruction pointer
    text = re.sub(r'FUN_14001ea10\(\(longlong\)local_([0-9a-f]+),',
                  lambda m: 'EvalText(local_%x,' % (int(m.group(1), 16) - 0x158), text)
    # std::map of message id -> index in the file (0x141dd91b0 per script buffer)
    text = re.sub(r'\n\s*(\w+) = \(undefined8 \*\)\(\*\(undefined8 \*\*\)\(&DAT_141dd91b0 \+ \(ulonglong\)(\w+) \* 0x10\)\)\[1\];'
                  r'.*?\n(\s*\w+ = )\*\(uint \*\)\(\w+ \+ 4\);', r'\n\3MesIndex(\2,local_38[0]);', text, flags=re.S)
    # an address folded into pointer arithmetic: (p - &table) in bytes
    text = re.sub(r'\(longlong\)\((\w+) \+ -0x50083568\)', r'(longlong)((longlong)\1 - (longlong)&DAT_14020d5a0)', text)
    # the constant buffers of the shaders: copies between buffers that do not exist here
    text = re.sub(r'\n\s*(?:\w+|\*\([^;]*?) = 0;(?=\n\s*if \(0 < DAT_141d5)', '', text)
    text = re.sub(r'\n\s*if \(0 < DAT_141d5\w+\) \{\s*memcpy\([^;]*;\s*\}', '', text)
    text = re.sub(r'\n\s*if \(0 < \*\(int \*\)\([^{]*?\+ 100\)\) \{\s*memcpy\([^;]*;\s*\}', '', text)
    text = re.sub(r'\n\s*DAT_1405872b8 = [^;]*;', '', text)
    text = re.sub(r'\n\s*std::_Xout_of_range\([^;]*;', '', text)
    # calls of the debugger trap after a bounds check
    text = re.sub(r'\n\s*(\w+) = \(code \*\)swi\(3\);\n\s*(?:(\w+) = )?\(\*\1\)\(\);(?:\n\s*return \2;)?', '', text)
    text = re.sub(r'\n[^\n;]*IMAGE_DOS_HEADER_140000000\.[^;]*;', '', text)
    text = text.replace('&IMAGE_DOS_HEADER_140000000', '0')
    # a part of a vector is assigned
    text = re.sub(r'\b(DAT_14\w+|auVar\d+)\._(\d+)_(\d)_ =\s*([^;]*);', r'SetSub<\2, \3>(\1, \4);', text)
    if address in RETURNS:
        text = re.sub(r'^(\s*)void ', r'\1%s ' % RETURNS[address], text, count=1)
        text = re.sub(r'\breturn;', 'return 0;', text)
    return text
