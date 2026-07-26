# Learning Record 0001 — Python Crash Course

## Date
2026-07-26

## Module
Module 0 — Python Crash Course (Track 1: Foundations)

## Concepts Covered
- Python primitive types: int, float, str, bool
- Lists and list comprehension
- Dicts (dictionaries)
- Functions and `def`
- Classes and `__init__`
- Dot product (preview — full treatment in Module 2)
- ReLU activation (preview — full treatment in Module 6)
- Floating-point representation error
- Dynamic typing and its risks

## Key Insights
1. In ML, everything is a `float`. Weights, inputs, outputs — all floats.
2. Python is the interface, not the engine. Heavy computation happens in compiled C/C++ under the hood (via NumPy, PyTorch).
3. The dot product is the single most important operation in neural networks. Every neuron computes one.
4. A neuron is a weighted vote: inputs × weights + bias → activation.
5. ReLU = `max(0, x)`. Creates the "dead neuron" risk if output is always negative.
6. Floating-point errors compound across billions of operations — numerical stability matters.
7. Dynamic typing means type errors surface at runtime, not compile time.

## Skills Acquired
- Can read and write basic Python (types, lists, dicts, functions, classes)
- Can implement a dot product function
- Can build a Neuron class with forward pass
- Understands the relationship between Python types and ML data

## Zone of Proximal Development
- Learner is comfortable with code concepts (functions, classes, types)
- Python-specific syntax (list comprehensions, f-strings, `zip`) is new but accessible
- Math concepts (dot product, ReLU) were introduced as previews — not yet mastered
- Ready for NumPy (Module 1) which replaces Python lists with arrays

## Knowledge Gaps (for future reinforcement)
- Dot product: geometric meaning (vector alignment) — defer to Module 2
- ReLU: why it works, alternatives (Leaky ReLU, GELU) — defer to Module 6
- Floating-point: IEEE 754 standard, numerical stability techniques — defer to Module 8
- Weight initialization: why random, what distributions — defer to Module 7

## Quiz Results
- Not yet taken (learner should complete the 5-question quiz)

## Next Lesson
0002 — NumPy Crash Course
