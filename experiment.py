from still import compile_source, run

FORMS = {
    'tail': '(def sum (n a) (if0 n a (sum (- n 1) (+ n a)))) (def main () (sum {} 0))',
    'ordinary': '(def sum (n) (if0 n 0 (+ n (sum (- n 1))))) (def main () (sum {}))'
}

if __name__ == '__main__':
    print('form,n,result,steps,bindings,peak_slots,depth,pairs')
    for n in (0, 10, 100, 1000, 10000):
        for label, template in FORMS.items():
            result, metrics = run(compile_source(template.format(n)))
            assert result == n * (n + 1) // 2
            print(label, n, result, *metrics.values(), sep=',')
