/* Sensei — Quiz Widget
   Reusable quiz component. Include this script at the bottom of any lesson.
   Usage in HTML:
   <div class="quiz-card" data-quiz="q1">
     <h4>Q1 — Category</h4>
     <p class="question">Question text?</p>
     <ul class="quiz-options">
       <li onclick="selectAnswer(this,'q1',false)">Wrong answer</li>
       <li onclick="selectAnswer(this,'q1',true)">Correct answer</li>
       <li onclick="selectAnswer(this,'q1',false)">Wrong answer</li>
     </ul>
     <div class="quiz-explanation" id="q1-exp">Explanation here.</div>
   </div>
*/

var senseiScore = 0;
var senseiAnswered = 0;
var senseiTotal = 0;
var senseiAnsweredSet = new Set();

// Count total quiz cards on page load
document.addEventListener('DOMContentLoaded', function() {
  senseiTotal = document.querySelectorAll('.quiz-card').length;
  var scoreEl = document.getElementById('sensei-score');
  if (scoreEl) { scoreEl.textContent = senseiScore; }
  var totalEl = document.getElementById('sensei-total');
  if (totalEl) { totalEl.textContent = senseiTotal; }
});

function selectAnswer(li, qId, isCorrect) {
  if (senseiAnsweredSet.has(qId)) { return; }
  senseiAnsweredSet.add(qId);
  senseiAnswered++;

  var opts = li.parentElement.querySelectorAll('li');
  opts.forEach(function(o) {
    o.style.pointerEvents = 'none';
    o.style.opacity = '0.6';
  });

  if (isCorrect) {
    li.classList.add('correct');
    li.style.opacity = '1';
    senseiScore++;
  } else {
    li.classList.add('incorrect');
    li.style.opacity = '1';
  }

  var exp = document.getElementById(qId + '-exp');
  if (exp) { exp.classList.add('visible'); }

  var scoreEl = document.getElementById('sensei-score');
  if (scoreEl) { scoreEl.textContent = senseiScore; }

  var progEl = document.getElementById('sensei-prog-fill');
  if (progEl) {
    progEl.style.width = (senseiAnswered / senseiTotal * 100) + '%';
  }
}

function resetQuiz() {
  senseiScore = 0;
  senseiAnswered = 0;
  senseiAnsweredSet.clear();

  var scoreEl = document.getElementById('sensei-score');
  if (scoreEl) { scoreEl.textContent = '0'; }

  var progEl = document.getElementById('sensei-prog-fill');
  if (progEl) { progEl.style.width = '0%'; }

  document.querySelectorAll('.quiz-card').forEach(function(c) {
    c.querySelectorAll('li').forEach(function(l) {
      l.classList.remove('correct','incorrect');
      l.style.pointerEvents = '';
      l.style.opacity = '';
    });
    var exp = c.querySelector('.quiz-explanation');
    if (exp) { exp.classList.remove('visible'); }
  });
}
