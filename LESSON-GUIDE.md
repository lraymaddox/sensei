# Sensei — Lesson Authoring Guide

## File Structure
- Lessons go in `~/Jarvis/projects/sensei/lessons/`
- Filename: `NNNN-kebab-case-title.html` (4-digit number, zero-padded)
- Shared CSS: `<link rel="stylesheet" href="../assets/sensei.css">`
- Shared quiz JS: `<script src="../assets/quiz.js"></script>` (at bottom of body)

## HTML Template

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sensei — Lesson NNNN: Title</title>
<link rel="stylesheet" href="../assets/sensei.css">
</head>
<body>

<h1>📚 Module X, Lesson NNNN: Title</h1>
<p><em>One-sentence orienting description.</em></p>

<!-- Mental model callout (use throughout) -->
<div class="mental-model">
<strong>Mental Model:</strong> analogy here
</div>

<!-- Navigation bar -->
<nav class="nav-bar">
<a href="#section-id">Section</a>
...
</nav>

<!-- Sections (5-8 per lesson) -->
<section id="section-id">
<h2>Section Title</h2>
...
</section>

<!-- Quiz (5 questions, ALWAYS include) -->
<section id="quiz">
<h2>🎯 Knowledge Check</h2>
<div id="sensei-quiz-banner" style="background: var(--blue-bg); padding: 0.5rem 1rem; border-radius: 4px; margin-bottom: 1.5rem;">
<strong>Score: <span id="sensei-score">0</span> / <span id="sensei-total">0</span></strong>
</div>

<div class="quiz-card" data-quiz="q1">
<h4>Q1 — Category</h4>
<p class="question">Question text?</p>
<ul class="quiz-options">
<li onclick="selectAnswer(this,'q1',false)">Wrong</li>
<li onclick="selectAnswer(this,'q1',true)">Correct</li>
<li onclick="selectAnswer(this,'q1',false)">Wrong</li>
</ul>
<div class="quiz-explanation" id="q1-exp">Explanation.</div>
</div>
... (5 questions total)

<div style="text-align: center; margin: 2rem 0;">
<button onclick="resetQuiz()" style="background: var(--surface); color: var(--accent); border: 1px solid var(--border); padding: 0.75rem 1.5rem; border-radius: 4px; cursor: pointer; font-family: inherit;">Reset Quiz</button>
</div>
</section>

<!-- Next steps -->
<section id="next-steps">
<h2>🚀 What's Next</h2>
...
</section>

<nav class="nav-bar">
<a href="PREVIOUS.html">← Previous</a>
<a href="NEXT.html">Next →</a>
</nav>

<script src="../assets/quiz.js"></script>
</body>
</html>
```

## Required Components Per Lesson

### 1. Math Protocol (MANDATORY for any math concept)
Every formula gets the 5-step treatment:
1. **Greek symbol table** — define EVERY non-ASCII symbol before it appears
2. **Plain-English formula** — one sentence: what does it compute?
3. **Step-by-step derivation** — every algebraic step, one operation per line
4. **Numerical example** — substitute real numbers, show the result
5. **One-line intuition** — memorable hook/analogy

### 2. Real Code Execution (MANDATORY)
- Write Python code that demonstrates the concept
- Run it via `python3 -c "..."` or write to /tmp and run
- Embed the ACTUAL output in `<pre>` blocks
- NEVER fabricate output — if you can't run it, say so

### 3. Mental Models (3+ per lesson)
```html
<div class="mental-model">
<strong>Mental Model:</strong> analogy that builds intuition
</div>
```

### 4. Warning / Key Insight Boxes (2+ per lesson)
```html
<div class="warning-box">
<strong>Key insight:</strong> or <strong>Risks & Edge Cases:</strong>
</div>
```

### 5. Concept Cards
```html
<div class="concept-card">
<h3>Title</h3>
<p>Explanation</p>
</div>
```

### 6. Quiz (5 questions, MANDATORY)
- Multiple choice (3-4 options)
- Mix question types: structure, logic, behavior, boundary, system-thinking
- Every answer has an explanation revealed on click
- Map to the quiz.js widget (data-quiz, onclick="selectAnswer")

### 7. Navigation Links
- Previous lesson ← Next lesson
- Use correct filenames (check the lesson list)

## CSS Classes Available
- `.concept-card` — left-border accent card
- `.mental-model` — blue-tinted callout
- `.warning-box` — amber-tinted callout
- `.symbol-table` — styled table for Greek letters
- `.quiz-card`, `.quiz-options`, `.quiz-explanation` — quiz styling
- `.flow-diagram`, `.flow-accent` — step-by-step flow
- `.nav-bar` — navigation bar
- Syntax: `.kw`, `.fn`, `.str`, `.cm`, `.tp`, `.num`, `.var` for code highlighting

## Writing Style
- Teach, don't document. "Here's how to think about it" not API-reference style.
- Every major concept needs an analogy.
- Trace flows end-to-end. Show how data moves.
- Call out what's surprising or easy to misunderstand.
- Use real source code with real paths.
- Keep snippets focused (5-15 lines that matter).
- Build incrementally. Each section builds on the previous.

## Lesson Length
- Target 15-25KB per lesson HTML
- 5-8 sections per lesson
- 5 quiz questions per lesson
- 3+ mental models, 2+ warning boxes
