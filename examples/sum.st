(def sum (n acc)
  (if0 n acc (sum (- n 1) (+ acc n))))
(def main () (sum 1000 0))
