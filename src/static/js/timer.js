const timer = document.getElementById("timer");
let secondsLeft = parseInt(timer.dataset.seconds);

function showTime() {
    const minutes = Math.floor(secondsLeft / 60);
    const seconds = secondsLeft % 60;
    timer.textContent = minutes + ":" + String(seconds).padStart(2, "0");

    if (secondsLeft <= 60) {
        document.getElementById("quiz-timer").classList.add("timer-low");
    }

    if (secondsLeft <= 0) {
        timer.textContent = "Time is up - submitting...";
        document.getElementById("quiz-form").submit();
        return;
    }

    secondsLeft = secondsLeft - 1;
    setTimeout(showTime, 1000);
}

showTime();