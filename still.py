"""Still v0. Blocks have implicit, consecutive result numbers."""
import re
import sys


def parse(source):
    tokens = re.findall(r'[^()\s]+|[()]', re.sub(r';[^\n]*', '', source))[::-1]

    def read():
        if not tokens or tokens[-1] == ')':
            raise ValueError('expected expression')
        token = tokens.pop()
        if token != '(':
            return int(token) if re.fullmatch('-?[0-9]+', token) else token
        items = []
        while tokens and tokens[-1] != ')':
            items.append(read())
        if not tokens:
            raise ValueError('missing )')
        tokens.pop()
        return items

    forms = []
    while tokens:
        forms.append(read())
    return forms


OPS = {'+': 'add', '-': 'sub', 'pair': 'pair', 'fst': 'fst', 'snd': 'snd'}
ARITY = {'add': 2, 'sub': 2, 'pair': 2, 'fst': 1, 'snd': 1}


def name(x):
    return isinstance(x, str) and re.fullmatch('[a-zA-Z_][a-zA-Z_0-9]*', x)


def compile_source(source):
    blocks = {}
    bodies = {}
    for form in parse(source):
        if not isinstance(form, list) or len(form) != 4 or form[0] != 'def':
            raise ValueError('expected (def name (params...) body)')
        _, f, args, body = form
        if (not name(f) or f in blocks or f in OPS or f in ('let', 'if0')
                or not isinstance(args, list) or not all(map(name, args))
                or len(set(args)) != len(args)):
            raise ValueError('invalid definition')
        blocks[f] = (len(args), [])
        bodies[f] = (args, body)

    def emit(block, env, x, tail=False):
        n, code = blocks[block]

        def result(*ins):
            code.append(ins)
            return n + len(code) - 1

        if isinstance(x, int):
            r = result('lit', x)
        elif isinstance(x, str) and x in env:
            r = env[x]
        elif isinstance(x, list) and x and isinstance(x[0], str):
            op, *xs = x
            if op == 'let' and len(xs) == 3 and name(xs[0]):
                key, value, body = xs
                bound = emit(block, env, value)
                return emit(block, {**env, key: bound}, body, tail)
            if op == 'if0' and len(xs) == 3:
                if not tail:
                    raise ValueError('if0 requires tail position in v0')
                test = emit(block, env, xs[0])
                targets = []
                for branch in xs[1:]:
                    label = '@' + str(len(blocks))
                    blocks[label] = (len(env), [])
                    targets.append(label)
                    emit(label, dict(zip(env, range(len(env)))), branch, True)
                code.append(('brz', test, *targets, *env.values()))
                return
            if op in OPS and len(xs) == ARITY[OPS[op]]:
                r = result(OPS[op], *(emit(block, env, a) for a in xs))
            elif op in bodies and len(xs) == blocks[op][0]:
                operands = [emit(block, env, a) for a in xs]
                if tail:
                    code.append(('go', op, *operands))
                    return
                r = result('call', op, *operands)
            else:
                raise ValueError('unknown operator or wrong arity: ' + op)
        else:
            raise ValueError('invalid or unbound expression: ' + repr(x))
        if tail:
            code.append(('ret', r))
        return r

    for f, (args, body) in bodies.items():
        emit(f, dict(zip(args, range(len(args)))), body, True)
    verify(blocks)
    return blocks


def verify(blocks):
    if 'main' not in blocks or blocks['main'][0] != 0:
        raise ValueError('expected main with no parameters')
    for f, (n, code) in blocks.items():
        if type(n) != int or n < 0 or not code:
            raise ValueError('invalid block')
        for i, (op, *a) in enumerate(code):
            if (op in ('ret', 'brz', 'go')) != (i == len(code) - 1):
                raise ValueError('invalid terminator in ' + f)
            refs = a
            if op == 'lit' and len(a) == 1 and type(a[0]) == int:
                refs = []
            elif op in ('go', 'call', 'brz'):
                branch = op == 'brz'
                if len(a) < (3 if branch else 1):
                    raise ValueError('missing target')
                targets = a[1:3] if branch else a[:1]
                args = a[3:] if branch else a[1:]
                if any(t not in blocks or blocks[t][0] != len(args) for t in targets):
                    raise ValueError('bad transfer')
                refs = a[:1] + args if branch else args
            elif len(a) != ARITY.get(op, 1 if op == 'ret' else -1):
                raise ValueError('bad instruction')
            if any(type(r) != int or not 0 <= r < n + i for r in refs):
                raise ValueError('invalid operand in ' + f)


def integer(x):
    if type(x) != int:
        raise TypeError('expected integer')
    return x


def run(blocks, limit=1000000):
    verify(blocks)
    stack = []
    f, pc, frame = 'main', 0, []
    saved = peak = bindings = pairs = depth = 0
    for step in range(1, limit + 1):
        op, *a = blocks[f][1][pc]
        pc += 1
        if op in ('go', 'call', 'brz'):
            if op == 'brz':
                target = a[1] if integer(frame[a[0]]) == 0 else a[2]
                args = a[3:]
            else:
                target, *args = a
            if op == 'call':
                stack.append((f, pc, frame))
                saved += len(frame)
                depth = max(depth, len(stack))
            f, pc, frame = target, 0, [frame[i] for i in args]
            bindings += len(frame)
        else:
            if op == 'ret':
                value = frame[a[0]]
                if not stack:
                    return value, dict(steps=step, bindings=bindings,
                                       peak_slots=peak, depth=depth, pairs=pairs)
                f, pc, frame = stack.pop()
                saved -= len(frame)
            elif op == 'lit':
                value = a[0]
            elif op in ('fst', 'snd'):
                pair = frame[a[0]]
                if type(pair) != tuple:
                    raise TypeError('expected pair')
                value = pair[op == 'snd']
            else:
                x, y = (frame[i] for i in a)
                if op == 'pair':
                    value = (x, y)
                    pairs += 1
                elif op == 'add':
                    value = integer(x) + integer(y)
                else:
                    value = integer(x) - integer(y)
            frame.append(value)
            bindings += 1
        peak = max(peak, saved + len(frame))
    raise RuntimeError('instruction limit reached')


if __name__ == '__main__':
    with open(sys.argv[1]) as src:
        program = compile_source(src.read())
    if '--dump' in sys.argv:
        for label, (arity, code) in program.items():
            print(f'{label}/{arity}')
            for i, ins in enumerate(code, arity):
                print('  ', f'%{i} =' if i < arity + len(code) - 1 else '', *ins)
    print(*run(program))
