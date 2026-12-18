; Positive values denote handles. Nonpositive fields encode scalar data.
; Ghost allocation order gives handles consecutive ranks; no global counter
; is required of an implementation. Zero in the ticket map means empty.
(set-logic ALL)
(declare-fun live (Int) Bool)
(declare-fun root (Int Int) Bool)
(declare-fun msg (Int) Int)
(declare-fun field (Int Bool) Int)
(declare-const next Int)
(declare-const node Int)
(declare-const ticket Int)
(declare-const src Int)
(declare-const side Bool)
(declare-const x Int)
(declare-const y Int)
(declare-fun keep (Int) Bool)

(declare-datatypes () ((Op init publish project send receive release collect)))
(declare-const op Op)
(define-fun local ((v Int)) Bool (or (<= v 0) (root node v)))
(define-fun child () Int (field src side))
(define-fun enabled () Bool
  (and (=> (= op publish) (and (local x) (local y)))
       (=> (= op project) (root node src))
       (=> (= op send) (and (root node src) (= (msg ticket) 0)))
       (=> (= op receive) (> (msg ticket) 0))
       (=> (= op release) (root node src))))

; A conservative collector may retain extra objects. It must cover local
; and in-flight roots and be closed under edges from retained objects.
(declare-const protectMessages Bool)
(declare-const protectChildren Bool)
(define-fun safeCollection () Bool
  (and (forall ((i Int) (j Int)) (=> (root i j) (keep j)))
       (forall ((i Int)) (=> (and protectMessages (> (msg i) 0)) (keep (msg i))))
       (forall ((i Int) (b Bool))
          (=> (and protectChildren (live i) (keep i) (> (field i b) 0))
              (keep (field i b))))))

(define-fun next2 () Int (ite (= op init) 1 (ite (= op publish) (+ next 1) next)))
(define-fun live2 ((h Int)) Bool
  (and (distinct op init)
       (or (and (= op publish) (= h next))
           (and (live h) (or (distinct op collect) (keep h))))))
(define-fun field2 ((h Int) (b Bool)) Int
  (ite (and (= op publish) (= h next)) (ite b x y) (field h b)))
(define-fun root2 ((n Int) (h Int)) Bool
  (and (distinct op init)
       (or (and (root n h) (not (and (= op release) (= n node) (= h src))))
           (and (= n node)
                (or (and (= op publish) (= h next))
                    (and (= op project) (> child 0) (= h child))
                    (and (= op receive) (= h (msg ticket))))))))
(define-fun msg2 ((t Int)) Int
  (ite (= op init) 0
    (ite (and (= op send) (= t ticket)) src
      (ite (and (= op receive) (= t ticket)) 0 (msg t)))))

; Induction hypothesis. The two sides are arbitrary, including both fields.
(define-fun invariant () Bool
  (and (> next 0)
    (forall ((n Int) (h Int)) (=> (root n h) (live h)))
    (forall ((n Int)) (or (= (msg n) 0) (live (msg n))))
    (forall ((h Int) (b Bool))
      (=> (live h)
          (and (> h 0) (< h next)
               (or (<= (field h b) 0)
                   (and (live (field h b)) (< (field h b) h))))))))

; Free constants witness a violation at any node, ticket, object or field.
(declare-const N Int)
(declare-const H Int)
(declare-const B Bool)
(define-fun post () Bool
  (and (> next2 0)
       (=> (root2 N H) (live2 H))
       (or (= (msg2 N) 0) (live2 (msg2 N)))
       (=> (live2 H)
           (and (> H 0) (< H next2)
                (or (<= (field2 H B) 0)
                    (and (live2 (field2 H B)) (< (field2 H B) H)))))
       (=> (distinct op init)
           (and (>= next2 next)
                (=> (< H next) (= (field2 H B) (field H B)))
                (=> (and (< H next) (live2 H)) (live H))))))
(assert (=> (distinct op init) invariant))
(assert enabled)
(assert (=> (= op collect) safeCollection))
