"""Translate functions of the CHAOS;HEAD NOAH Game_Steam.exe (x64) from a Ghidra decompile into C++ for the engine.

usage: python translate_ui.py <dir with all.c data.txt access.txt faccess.txt gtypes.txt> <Game_Steam.exe> <out dir>

The functions to translate and the ones the engine provides are listed in ui_functions.txt. The globals of the
original keep their addresses: Emu::Mem is one block that covers .rdata/.data (0x1401b2000..0x141df4000), so the
decompiled address arithmetic keeps its meaning (pointers have 8 bytes on both sides).

Of the original's initialised data the generated file has only what the translated and the handwritten code read:
- a constant or variable that is read by its name: its own bytes
- a table, an address that is taken: up to the next address in use, or the size ui_functions.txt gives (d)
- the tables that the pointers of a listed pointer table (p) lead to; no other pointer is followed
That is coordinates, colours, times, character widths, the glyph order of a font and lists of file numbers. Shaders,
messages and other text are refused (check_data).

Generated: noahcode.cpp, noahfuncs.h, noahglobals.h. Do not edit them; corrections go into ui_fixes.py.
"""
import bisect
import collections
import os
import re
import struct
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import ui_fixes  # noqa: E402

src, exe, out = sys.argv[1:4]
LO, HI = 0x1401b2000, 0x141df4000

translate, shims, tables, pointer_tables = [], [], {}, {}
for line in open(os.path.join(here, 'ui_functions.txt'), encoding='utf-8'):
    line = line.split('#')[0].split()
    if not line:
        continue
    kind = line[0]
    if kind == 't':
        translate += [int(x, 16) for x in line[1:]]
    elif kind == 'x':
        shims += [int(x, 16) for x in line[1:]]
    elif kind in 'dp':  # the size of a table, of a table of pointers
        tables[int(line[1], 16)] = int(line[2], 0)
        if kind == 'p':
            pointer_tables[int(line[1], 16)] = int(line[2], 0)

text = open(os.path.join(src, 'all.c'), encoding='utf-8').read()
funcs = {int(m.group(1), 16): m.group(0) for m in
         re.finditer(r'// ===== \S+ @ (\w+)\n.*?(?=\n// =====|\Z)', text, re.S)}

types = {}
for line in open(os.path.join(src, 'data.txt'), encoding='utf-8'):
    p = line.split(None, 2)
    types[int(p[0], 16)] = (int(p[1]), p[2].strip())
access = {}
for line in open(os.path.join(src, 'access.txt')):
    p = line.split()
    access[int(p[0], 16)] = [(x.split(':')[0], int(x.split(':')[1])) for x in p[1:]]

# the same by function: {function: {address: {'16i', '4f', ...}}}
faccess = collections.defaultdict(dict)
for line in open(os.path.join(src, 'faccess.txt')):
    p = line.split()
    faccess[int(p[0], 16)][int(p[1], 16)] = set(p[2:])

# the type the decompiler inferred for a global in a function (it does not write it into the text):
# {function: {address: type}}
gtypes = collections.defaultdict(dict)
for line in open(os.path.join(src, 'gtypes.txt'), encoding='utf-8'):
    p = line.rstrip('\n').split(' ', 2)
    if re.fullmatch('[0-9a-f]+', p[1]):
        gtypes[int(p[0], 16)][int(p[1], 16)] = p[2]

d = open(exe, 'rb').read()
pe = struct.unpack_from('<I', d, 0x3c)[0]
base = struct.unpack_from('<Q', d, pe + 48)[0]
nsec, = struct.unpack_from('<H', d, pe + 6)
opt, = struct.unpack_from('<H', d, pe + 20)
secs = []
for i in range(nsec):
    vs, va, rs, rp = struct.unpack_from('<IIII', d, pe + 24 + opt + 40 * i + 8)
    secs.append((base + va, vs, rs, rp))


def initialised(addr, n):
    for va, vs, rs, rp in secs:
        if va <= addr < va + rs:
            return d[rp + addr - va: rp + min(addr - va + n, rs)]
    return b''


SCALAR = {'undefined': 'uint8_t', 'undefined1': 'uint8_t', 'byte': 'uint8_t', 'bool': 'uint8_t', 'char': 'signed char',
          'undefined2': 'uint16_t', 'ushort': 'uint16_t', 'word': 'uint16_t', 'short': 'int16_t',
          'undefined4': 'undefined4', 'int': 'int32_t', 'uint': 'uint32_t', 'dword': 'uint32_t', 'float': 'float',
          'double': 'double', 'undefined8': 'uint64_t', 'qword': 'uint64_t', 'longlong': 'int64_t'}
BYACC = {'1i': 'uint8_t', '1s': 'signed char', '2i': 'uint16_t', '2s': 'int16_t', '4i': 'int32_t', '4s': 'int32_t',
         '4f': 'float', '8i': 'uint64_t', '8d': 'double', '4d': 'float'}


def ctype(name, a):
    if a in ui_fixes.TYPES:
        return ui_fixes.TYPES[a]
    size, ty = types.get(a, (0, ''))
    if name.startswith('PTR'):
        return 'uint8_t*'
    if name.startswith('_'):
        # wider than what Ghidra defined there: the widest access
        acc = [k for k, _ in access.get(a, [])]
        for k in ('8i', '4f', '4i', '4s', '2i', '2s'):
            if k in acc:
                return BYACC[k]
        return 'int32_t'
    if ty in SCALAR and ty != 'undefined':
        return SCALAR[ty]
    if '*' in ty or ty == 'pointer':
        return 'uint8_t*'
    if a in access and size == 0:
        return None  # decided by use, see below
    return 'uint8_t'


INFERRED = {'int': 'int32_t', 'uint': 'uint32_t', 'undefined4': 'undefined4', 'float': 'float', 'short': 'int16_t',
            'ushort': 'uint16_t', 'undefined2': 'uint16_t', 'char': 'signed char', 'byte': 'uint8_t', 'bool': 'uint8_t',
            'undefined1': 'uint8_t', 'longlong': 'int64_t', 'ulonglong': 'uint64_t', 'undefined8': 'uint64_t'}


def width_of(t):
    return {'float': 4, 'double': 8, 'signed char': 1, 'undefined4': 4}.get(t) or int(re.search(r'\d+', t).group(0)) // 8


def inferred(f, s):
    """T<n>_DAT_x names for globals whose type in this function is known"""
    kinds = list(INFERRED)

    def one(m):
        a = int(m.group(2), 16)
        ty = gtypes[f].get(a)
        if a in ui_fixes.TYPES or ty not in INFERRED:
            return m.group(0)
        if m.group(1):  # an address: arithmetic on it counts in elements of the type of the global
            have, want = ctype(m.group(0)[1:], a) or 'uint8_t', INFERRED[ty]
            if '*' in have or width_of(have) != width_of(want):
                return m.group(0)
        return '%sT%d_DAT_%s' % (m.group(1), kinds.index(ty), m.group(2))
    return re.sub(r'(&?)\b_?(?:DAT|UNK)_(14[0-9a-f]{7})\b', one, s)


def widths(f, s):
    """Ghidra writes copies of 16 bytes as two or four assignments to _DAT_x, _DAT_x+8 / +4..., so the width of such a
    name depends on the function. Returns the text with W8_/W4_ names where it differs from the type of the global."""
    acc = faccess.get(f, {})
    here = {int(x, 16) for x in re.findall(r'\b_?(?:DAT|UNK)_(14[0-9a-f]{7})\b', s)}

    def width(a):
        for at in (a, a - 8, a - 4, a - 12):
            w = acc.get(at, ())
            if '16i' in w:
                block = {x for x in range(at, at + 16, 4) if x in here}
                return 4 if at + 4 in block or at + 12 in block else 8
            if at == a and w:
                return 8 if '8i' in w else 4 if w & {'4i', '4f'} else 0
        # reached through a register: halves of 16 bytes when there are neighbours at 8 but none at 4
        if a % 8 == 0 and not {a + 2, a + 4} & here and (a + 8 in here or a - 8 in here and a - 4 not in here):
            return 8
        return 0

    def one(m):
        a = int(m.group(1), 16)
        if a in ui_fixes.TYPES:
            return m.group(0)
        w = width(a)
        have = 8 if (ctype(m.group(0), a) or '') in ('uint64_t', 'int64_t', 'double', 'uint8_t*') else 4
        return 'W%d_DAT_%s' % (w, m.group(1)) if w and w != have else m.group(0)
    return re.sub(r'\b_(?:DAT|UNK)_(14[0-9a-f]{7})\b', one, s)


LOCAL = re.compile(r'^( +)((?:unsigned )?\w+) (\**)(local_(?:res)?|[A-Za-z]*Stack_)([0-9a-f]+)((?: ?\[\d+\])*);', re.M)


def frame(s):
    """Ghidra splits a buffer on the stack into neighbouring variables, and the code writes across them. The number in
    the name is the distance from the return address: put them all into one block with that layout."""
    decl = list(LOCAL.finditer(s))
    if not any(m.group(6) or '&' + m.group(4) + m.group(5) in s for m in decl):  # only plain variables
        return s
    low = max([int(m.group(5), 16) for m in decl if m.group(4) != 'local_res'] or [0])
    low = (low + 15) & ~15
    high = max([int(m.group(5), 16) + 16 for m in decl if m.group(4) == 'local_res'] or [0])

    def one(m):
        n = int(m.group(5), 16)
        name = m.group(4) + m.group(5)
        at = low + n if m.group(4) == 'local_res' else low - n
        dims = m.group(6).replace(' ', '')
        return '%s%s %s(&%s)%s = *reinterpret_cast<%s %s(*)%s>(StackFrame + %d);' % (
            m.group(1), m.group(2), m.group(3), name, dims, m.group(2), m.group(3), dims, at)
    s = LOCAL.sub(one, s)
    k = s.index('{') + 1
    return s[:k] + '\n  alignas(16) uint8_t StackFrame[%d];' % (low + high + 16) + s[k:]


def split_args(s, i):
    """s[i] is just after '(': the arguments and the index after the closing parenthesis"""
    args, cur, depth = [], i, 1
    while True:
        c = s[i]
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth == 0:
                args.append(s[cur:i])
                return [a for a in args if a.strip()], i + 1
        elif c == ',' and depth == 1:
            args.append(s[cur:i])
            cur = i + 1
        elif c in '"\'':
            q, i = c, i + 1
            while s[i] != q:
                i += 2 if s[i] == '\\' else 1
        i += 1


def wrap_calls(s):
    out, i = [], 0
    for m in re.finditer(r'\bFUN_(14[0-9a-f]{7})\(', s):
        if m.start() < i:
            continue
        args, j = split_args(s, m.end())
        out.append(s[i:m.end()] + ', '.join('Cv(%s)' % wrap_calls(a.strip()) for a in args) + ')')
        i = j
    return ''.join(out) + s[i:]


def check_code(a, s):
    # an integer the decompiler shows as a float: no such constant occurs in the original
    for x in re.findall(r'(?<![\w.])\d+(?:\.\d+)?e-(?:3[89]|4\d)\b', s):
        raise SystemExit('%x: integer shown as a float: %s, correct it in ui_fixes.py' % (a, x))


body, protos, plain = [], [], []
known = set(translate)
for a in translate:
    f = funcs.get(a)
    if f is None:
        raise SystemExit('no decompile of %x' % a)
    f = f.split('\n', 1)[1]
    f = re.sub(r'/\*.*?\*/', '', f, flags=re.S)
    f = re.sub(r'\n[^\n;]*= DAT_140207010 \^[^;]*;', '', f)
    f = re.sub(r'\n\s*(?:FUN_1400e4be0|__security_check_cookie)\([^;]*\);', '', f)
    f = ui_fixes.apply(a, f)
    check_code(a, f)
    k = f.index('{')
    head, rest = f[:k].strip(), f[k:]
    head = re.sub(r'\s+', ' ', head).replace(' __fastcall', '').replace('undefined8 *64', 'undefined8 *')
    head = re.sub(r'\bchar\b', 'schar', head)
    protos.append(head + ';')
    rest = re.sub(r'\bchar\b', 'schar', rest)
    # the sign of a float is changed on its bits
    rest = re.sub(r'\(float\)\(\(uint\)([\w\[\]]+)\s*\^\s*\(uint\)([\w\[\]]+)\)', r'XorBits(\1, \2)', rest)
    rest = re.sub(r'\(uint\)(FLOAT_\w+)', r'__builtin_bit_cast(uint, \1)', rest)
    rest = re.sub(r'\bScrWork\b', 'ScrWorkP', rest)
    rest = re.sub(r'\bFlagWork\b', 'FlagWorkP', rest)
    rest = re.sub(r'\bcode \*', 'Code *', rest).replace('(code *)', '(Code *)').replace('(code **)', '(Code **)')
    rest = re.sub(r'\b(\w+)\._(\d)_(\d)_ = ([^;]*);', r'SetSub<\2, \3>(\1, \4);', rest)
    rest = re.sub(r'\b(\w+)\._(\d)_(\d)_', r'Sub<\2, \3>(\1)', rest)
    rest = re.sub(r'\bram0x0*([0-9a-f]+)\b', r'uRam\1', rest)
    rest = re.sub(r'\buRam0*(14[0-9a-f]{7})\b', r'_DAT_\1', rest)
    rest = re.sub(r'\bs_\w*?_(14[0-9a-f]{7})\b', r'DAT_\1', rest)
    plain.append(rest)
    rest = widths(a, inferred(a, rest))
    rest = frame(rest)
    rest = wrap_calls(rest)
    # assignments to pointer variables: Ghidra mixes signedness and integers with them
    for v in re.findall(r'^\s+[\w ]+?\s\*+\s?(\w+);', rest, re.M) + \
            re.findall(r'^\s+\w+ \*+\(&(\w+)\) = ', rest, re.M):
        rest = re.sub(r'(?<![\w*.>])(%s = )([^=][^;]*);' % v, r'\1(std::remove_reference_t<decltype(%s)>)(\2);' % v, rest)
    body.append('// 0x%x\n%s %s\n' % (a, head, rest))

code = '\n'.join(body)
called = {int(x, 16) for x in re.findall(r'\bFUN_(14[0-9a-f]{7})\b', code)}
shims = [a for a in shims if a not in known]
missing = sorted(called - known - set(shims))
if missing:
    print('neither translated nor provided:', ' '.join('%x' % x for x in missing))
    for x in missing:
        who = [('%x' % a) for a in translate if 'FUN_%x' % x in funcs[a]]
        print('  %x <- %s' % (x, ' '.join(who[:6])))
unused = set(shims) - called
if unused:
    print('provided but not called:', ' '.join('%x' % x for x in sorted(unused)))

# prototypes of the provided functions, from the decompile
for a in shims:
    f = funcs.get(a)
    if f is None or a not in called:
        continue
    f = re.sub(r'/\*.*?\*/', '', f.split('\n', 1)[1], flags=re.S)
    head = re.sub(r'\s+', ' ', f[:f.index('{')].strip())
    protos.append(re.sub(r'\bchar\b', 'schar', head) + ';')

macros, scalars, bases = [], {}, set()  # address: size of what is read by name, addresses taken
names = sorted(set(re.findall(r'\b((?:W[48]|T\d+)?_?(?:DAT|UNK|FLOAT|DOUBLE|PTR_\w+?|PTR|INT|BYTE|SHORT)_(14[0-9a-f]{7})(?:_\d)?)\b', code + ''.join(plain))))
for name, h in names:
    a = int(h, 16)
    m = re.search(r'_(14[0-9a-f]{7})_(\d)$', name)
    if m:
        a += int(m.group(2))
    if not LO <= a < HI:
        raise SystemExit('address out of range: ' + name)
    m = re.match(r'T(\d+)_', name)
    t = list(INFERRED.values())[int(m.group(1))] if m else \
        {'W8': 'uint64_t', 'W4': 'int32_t'}[name[:2]] if name[0] == 'W' else ctype(name, a)
    if t is None:
        acc = access[a][0][0]
        plain = re.search(r'(?<![&\w])%s\b(?!\s*\))' % name, code) or re.search(r'\(&%s\)\[' % name, code)
        t = BYACC.get(acc, 'uint8_t') if plain else 'uint8_t'
    if re.search(r'&%s\b' % name, code):
        bases.add(a)
    if re.search(r'(?<!&)\b%s\b' % name, code):
        wide = 16 if any('16i' in faccess[f].get(a, ()) for f in translate) else 0
        scalars[a] = max(scalars.get(a, 0), 8 if '*' in t else width_of(t), wide)
    macros.append('#define %s (*reinterpret_cast<%s*>(Emu::Mem + 0x%x))' % (name, t, a - LO))
for h in set(re.findall(r'\b0x(14[0-9a-f]{7})\b', code)):
    a = int(h, 16)
    if LO <= a < HI:
        bases.add(a)
# constants the handwritten files read
for name in ('noah.cpp', 'shim.cpp', 'save.cpp'):
    path = os.path.join(out, name)
    if os.path.exists(path):
        for t, h in re.findall(r'(?:\bG|\bAt)<(float|int|u?int\d+_t)>\(0x(14[0-9a-f]{7})\)',
                               open(path, encoding='utf-8').read()):
            scalars[int(h, 16)] = max(scalars.get(int(h, 16), 0), width_of(t) if t != 'int' else 4)
code = re.sub(r'\b0x(14[0-9a-f]{7})\b', lambda m: '(uint64_t)(Emu::Mem + 0x%x)' % (int(m.group(1), 16) - LO)
              if LO <= int(m.group(1), 16) < HI else m.group(0), code)

# pointers inside the initialised data, from the relocation table of the executable
reloc_rva, reloc_size = struct.unpack_from('<II', d, pe + 24 + 112 + 8 * 5)
relocs = []
block = initialised(base + reloc_rva, reloc_size)
k = 0
while k + 8 <= len(block):
    page, size = struct.unpack_from('<II', block, k)
    if size == 0:
        break
    for e in struct.unpack_from('<%dH' % ((size - 8) // 2), block, k + 8):
        if e >> 12 == 10 and LO <= base + page + (e & 0xfff) < HI:
            relocs.append(base + page + (e & 0xfff))
    k += size
relocs.sort()

# initialised data: {address: byte}
MAXTABLE = 0x2000
data, pointers = {}, {}


def take(a, n):
    for k, x in enumerate(initialised(a, n)):
        data[a + k] = x


for a, n in scalars.items():
    take(a, n)
for a, n in pointer_tables.items():
    for p in relocs[bisect.bisect_left(relocs, a):bisect.bisect_left(relocs, a + n)]:
        pointers[p], = struct.unpack('<Q', initialised(p, 8))
        bases.add(pointers[p])
labels = sorted(bases | set(tables))
for a in sorted(bases):
    if a in tables:
        end = a + tables[a]
    else:
        # elements of a table that are also read by name do not end it
        i = bisect.bisect_right(labels, a)
        end = labels[i] if i < len(labels) else HI
        if end - a > MAXTABLE and initialised(a, 1):
            raise SystemExit('%x: where does this table end? give its size in ui_functions.txt' % a)
    take(a, end - a)
for p in relocs:
    if p not in pointers:  # not followed: no address of the original either
        for k in range(8):
            data.pop(p + k, None)


def check_data():
    """only numbers: no shaders, notices, names or messages"""
    # looks like text: the glyph order of the font for names (75), the file numbers of the music library
    allowed = [(0x1401da080, 0x68), (0x1401d6d30, 0x30)]
    run, start = b'', 0
    for a in sorted(data) + [HI]:
        x = data.get(a, 0)
        if a != start + len(run) or not 32 <= x < 127:
            word = re.search(rb'[A-Za-z][A-Za-z_ .,:;/()-]{6,}', run)
            if not any(a0 <= start < a0 + n for a0, n in allowed) and (word or b'DXBC' in run or b'RDEF' in run):
                raise SystemExit('text in the data at %x: %r' % (start, run[:60]))
            run, start = b'', a + 1
            if 32 <= x < 127:
                start = a
        if 32 <= x < 127 and a < HI:
            run += bytes([x])


check_data()
rows = []
for o in sorted({a & ~15 for a, x in data.items() if x}):
    b = bytes(0 if o + k in data and any(p <= o + k < p + 8 for p in pointers if abs(p - o) < 16) else data.get(o + k, 0)
              for k in range(16))
    if any(b):
        rows.append('    {0x%x, {%s}},' % (o - LO, ','.join('%d' % x for x in b)))
prows = ['    {0x%x, 0x%x},' % (p - LO, pointers[p] - LO) for p in sorted(pointers)]
print('data bytes', len(data), 'not zero', sum(1 for x in data.values() if x), 'in constants',
      sum(scalars[a] for a in scalars if initialised(a, 1)), 'tables', len([a for a in bases if initialised(a, 1)]))
print('functions', len(translate), 'globals', len(macros), 'data rows', len(rows), 'pointers', len(pointers))

with open(os.path.join(out, 'noahglobals.h'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('#pragma once\n// Generated by tools/impacto/noah/translate_ui.py. Do not edit.\n// clang-format off\n')
    f.write('\n'.join(macros) + '\n')
with open(os.path.join(out, 'noahfuncs.h'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('#pragma once\n// Generated by tools/impacto/noah/translate_ui.py. Do not edit.\n// clang-format off\n')
    f.write('namespace Impacto {\nnamespace Noah {\n')
    f.write('\n'.join(protos) + '\n}  // namespace Noah\n}  // namespace Impacto\n')
with open(os.path.join(out, 'noahcode.cpp'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('// Generated by tools/impacto/noah/translate_ui.py from Game_Steam.exe. Do not edit.\n// clang-format off\n')
    f.write('#include "emu.h"\n#include "noahfuncs.h"\n#include "noahglobals.h"\n#include "patchtext.h"\n')
    f.write('#pragma clang diagnostic ignored "-Weverything"\n')
    f.write('namespace Impacto {\nnamespace Noah {\n')
    f.write('const Emu::DataRow Emu::InitialData[] = {\n' + '\n'.join(rows) + '\n};\n')
    f.write('const int Emu::InitialDataCount = %d;\n' % len(rows))
    f.write('const Emu::PointerRow Emu::InitialPointers[] = {\n' + '\n'.join(prows) + '\n};\n')
    f.write('const int Emu::InitialPointerCount = %d;\n\n' % len(prows))
    f.write(code)
    f.write('\n}  // namespace Noah\n}  // namespace Impacto\n')
